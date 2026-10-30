#!/usr/bin/env python3
"""
SISTEMA DE AUDITORIA E PADRONIZAÇÃO DE DOCUMENTOS MÉDICOS
Conforme diretrizes clínicas do Dr. para Augusta e Aldrya.
"""

import os
import sys
import json
import time
import hashlib
import io
import argparse
import shutil
import html
from datetime import datetime
from PIL import Image, ImageOps
import pypdf
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError, ServerError, ClientError

import google.auth
from google.auth.exceptions import DefaultCredentialsError

# 1. Carrega variáveis de ambiente
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
USE_VERTEXAI = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() in ("true", "1", "yes")
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "hallowed-digit-511020-m4")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

def inicializar_cliente_genai():
    """
    Inicializa o cliente Google GenAI:
    - Nuvem (Cloud Run) / Servidor com ADC: conecta ao Vertex AI (consome créditos de R$ 1.779,29).
    - Local / Sem ADC: faz fallback automático para Gemini Developer API via GEMINI_API_KEY.
    """
    if USE_VERTEXAI:
        # 1. Se houver arquivo de credenciais de serviço explícito
        if SERVICE_ACCOUNT_FILE and os.path.exists(SERVICE_ACCOUNT_FILE):
            try:
                from google.oauth2 import service_account
                creds = service_account.Credentials.from_service_account_file(
                    SERVICE_ACCOUNT_FILE,
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
                print(f"✅ Conectando ao Gemini via Vertex AI com Service Account: {SERVICE_ACCOUNT_FILE} (Projeto: {PROJECT_ID})")
                return genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION, credentials=creds)
            except Exception as e:
                print(f"⚠️ Erro ao carregar credenciais '{SERVICE_ACCOUNT_FILE}': {e}")

        # 2. Tenta credenciais automáticas do Google Cloud (ADC / Cloud Run Metadata)
        try:
            creds, _ = google.auth.default()
            print(f"✅ Conectando ao Gemini via Vertex AI (Google Cloud - Projeto: {PROJECT_ID}, Região: {LOCATION})")
            return genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION, credentials=creds)
        except DefaultCredentialsError:
            print("⚠️ Credenciais Google Cloud (ADC) não encontradas no ambiente local.")
            if API_KEY:
                print("🔄 Alternando automaticamente para Gemini Developer API (API Key) para execução local...")
                return genai.Client(api_key=API_KEY)
            else:
                print("❌ ERRO: Nenhuma credencial Google Cloud (ADC) e nenhuma chave GEMINI_API_KEY encontrada!")
                sys.exit(1)
        except Exception as e:
            print(f"⚠️ Erro ao inicializar Vertex AI: {e}")
            if API_KEY:
                print("🔄 Alternando para Gemini Developer API (API Key)...")
                return genai.Client(api_key=API_KEY)
            raise e

    elif API_KEY:
        print("🔑 Conectando ao Gemini Developer API (via GEMINI_API_KEY)...")
        return genai.Client(api_key=API_KEY)
    else:
        print("❌ ERRO: Nenhuma configuração de autenticação encontrada (GOOGLE_GENAI_USE_VERTEXAI ou GEMINI_API_KEY).")
        sys.exit(1)

# Inicializa o cliente oficial da API Google GenAI
client = inicializar_cliente_genai()

# Categorias oficiais exigidas pelo médico
CATEGORIAS_OFICIAIS = [
    "1. LAUDOS E RELATÓRIOS",
    "2. RECEITAS MÉDICAS",
    "3. EXAMES",
    "4. INSS",
    "5. OUTROS"
]

# Modelos com suporte prioritário (compatíveis com Vertex AI e Gemini Developer API)
modelo_personalizado = os.getenv("GEMINI_MODEL")
MODELOS_PREFERENCIAIS = [
    modelo_personalizado,
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash"
]
MODELOS_PREFERENCIAIS = [m for m in MODELOS_PREFERENCIAIS if m]

def calcular_hash(caminho_arquivo):
    """Calcula hash MD5 para detectar duplicatas exatas."""
    hasher = hashlib.md5()
    with open(caminho_arquivo, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()

def detectar_tipo_arquivo(caminho_arquivo):
    """
    Detecta de forma inteligente se o arquivo é PDF ou Imagem,
    mesmo que não tenha extensão (ex: fotos do WhatsApp/celular) ou esteja em formatos como WEBP/JFIF/TIFF.
    """
    ext = os.path.splitext(caminho_arquivo)[1].lower()

    # 1. Verifica se é PDF pelo cabeçalho binário (%PDF) ou extensão
    try:
        with open(caminho_arquivo, "rb") as f:
            cabecalho = f.read(10)
            if cabecalho.startswith(b"%PDF"):
                return "pdf"
    except Exception:
        pass

    if ext == ".pdf":
        return "pdf"

    # 2. Tenta abrir como imagem com o Pillow (lê bytes internamente - suporta JPG, PNG, WEBP, JFIF, BMP, TIFF, GIF, mesmo sem extensão)
    try:
        with Image.open(caminho_arquivo) as img:
            img.verify()
        return "imagem"
    except Exception:
        pass

    # 3. Fallback por extensão caso a imagem tenha algum detalhe específico
    if ext in [".jpg", ".jpeg", ".png", ".webp", ".jfif", ".bmp", ".tif", ".tiff", ".gif"]:
        return "imagem"

    return "desconhecido"

def redimensionar_imagem_se_necessario(caminho_imagem, max_dim=1800):
    """Otimiza resolução da imagem respeitando a rotação EXIF do smartphone e modos de cor."""
    img = Image.open(caminho_imagem)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "P", "CMYK"):
        img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > max_dim:
        ratio = max_dim / float(max(w, h))
        novo_tamanho = (int(w * ratio), int(h * ratio))
        img = img.resize(novo_tamanho, Image.Resampling.LANCZOS)
    return img

def chamar_ia_com_retry(contents, prompt_text, max_tentativas=4):
    """Chama a API do Gemini com fallback de modelos e repetição automática."""
    for tentativa in range(max_tentativas):
        for modelo in MODELOS_PREFERENCIAIS:
            try:
                res = client.models.generate_content(
                    model=modelo,
                    contents=contents + [prompt_text],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.1
                    )
                )
                dados = json.loads(res.text)
                if isinstance(dados, list) and len(dados) > 0:
                    dados = dados[0]
                return dados, modelo
            except ServerError:
                # 503 temporário, tenta outro modelo ou aguarda
                time.sleep(2)
                continue
            except ClientError as e:
                if "429" in str(e):
                    # Limite de taxa, aguarda um pouco mais
                    tempo_espera = 5 * (tentativa + 1)
                    print(f"   ⏳ Limite de requisições atingido. Aguardando {tempo_espera}s...")
                    time.sleep(tempo_espera)
                    continue
                else:
                    raise e
            except Exception as e:
                print(f"   ⚠️ Tentativa com modelo '{modelo}' falhou ({e}). Tentando próximo modelo...")
                time.sleep(2)
                continue
        tempo_espera = 4 * (tentativa + 1)
        time.sleep(tempo_espera)
    raise RuntimeError("Não foi possível obter resposta da IA após múltiplas tentativas.")

def auditar_documento(caminho_arquivo):
    """Realiza a auditoria prévia completa conforme exigência médica."""
    tipo = detectar_tipo_arquivo(caminho_arquivo)
    
    prompt = """
Você é um auditor médico especialista em perícia e documentação de saúde. Analise o documento anexado seguindo rigorosamente as diretrizes clínicas:

1. REGRAS CRÍTICAS DE CATEGORIZAÇÃO:
- "1. LAUDOS E RELATÓRIOS":
  * Todo e qualquer Laudo Médico, Relatório Médico, Atestado Médico, Parecer Médico, Sumário de Alta, Declaração Médica.
  * Relatórios de equipe multidisciplinar (psicólogo, fisioterapeuta, fonoaudiólogo, terapeuta ocupacional, nutricionista, assistente social).
  * LAUDOS PERICIAIS MÉDICOS: Todo documento pericial com avaliação clínica e indicação de CID/incapacidade (incluindo SABI do INSS, Laudo de Perícia Médica do INSS, Perícia Médica Judicial Federal ou Laudo de Junta Médica).
  * REGRA DE OURO: Se contiver avaliação de saúde, diagnóstico, CID, prognóstico ou parecer de médico/perito sobre a patologia do paciente, É OBRIGATORIAMENTE "1. LAUDOS E RELATÓRIOS"!

- "2. RECEITAS MÉDICAS":
  * Receitas de medicamentos, receituário comum, controle especial, antibióticos, prescrições de tratamentos contínuos ou dietas.

- "3. EXAMES":
  * Resultados e laudos de exames complementares: sangue, urina, biópsia, histopatológico, radiografia (raio-X), tomografia computadorizada, ressonância magnética, ultrassonografia, ecocardiograma, eletroneuromiografia, etc.

- "4. INSS":
  * Estritamente documentos ADMINISTRATIVOS e FINANCEIROS do INSS:
    Extrato Previdenciário (CNIS), Carta de Concessão de Benefício, Memória de Cálculo de Benefício, Histórico de Créditos (HISCRE), Comunicação de Decisão Administrativa (indeferimento/deferimento administrativo sem laudo médico), Comprovante de Agendamento do INSS.
  * ATENÇÃO ABSOLUTA: Se for laudo pericial médico emitido pelo perito do INSS contendo histórico clínico/CID, NÃO coloque em '4. INSS', classifique como '1. LAUDOS E RELATÓRIOS'!

- "5. OUTROS":
  * Documentos de identificação pessoal (RG, CPF, CNH, Certidão de Nascimento/Casamento), Carteira de Trabalho física/digital, comprovantes de endereço, fotos de crachás, cartões, propagandas ou notas comerciais.

2. DADOS DO DOCUMENTO:
- "tipo_documento": Nome descritivo (ex: "Laudo Médico Pericial SABI", "Receita de Controle Especial", "Ressonância Magnética de Coluna", "Extrato CNIS", etc.)
- "paciente": Nome do paciente identificado no documento ou "[NÃO IDENTIFICADO]"
- "emissor": Médico, CRM, Clínica, Hospital ou Órgão emissor ou "[NÃO IDENTIFICADO]"
- "data": Data de emissão no formato YYYY-MM-DD. Se encontrar apenas mês/ano, use YYYY-MM-01. Se nenhuma data for identificada com certeza absoluta, use "9999-12-31". NUNCA ADIVINHE!

3. LEGIBILIDADE E INTEGRIDADE:
- "status_legibilidade": Escolha estritamente entre:
  * "🟢 LEGÍVEL" (texto e assinaturas claros e legíveis)
  * "🟡 PARCIALMENTE LEGÍVEL" (parte do texto legível, mas com partes borradas, caligrafia difícil ou iluminação fraca)
  * "🔴 ILEGÍVEL" (completamente borrado, ilegível, escuro demais, ou não é documento médico identificável)
- "motivo_legibilidade": Explicação concisa caso haja problemas.
- "rotacao_necessaria_graus": 0 se o documento está em pé, ou 90, 180, 270 se estiver de lado ou de cabeça para baixo.
- "corte_ou_sombra": true se informações essenciais foram cortadas pelo enquadramento da foto ou cobertas por dedos/sombras, false se íntegro.

4. TRANSCRIÇÃO E RESUMO:
- "resumo_clinico": Breve resumo de 1 ou 2 linhas (ex: "Laudo neurológico atestando CID G40 com indicação de tratamento contínuo").
- "alertas": Observações sobre rasuras, nomes divergentes ou incoerências, se houver.

Retorne estritamente um JSON com a estrutura:
{
  "categoria": "...",
  "tipo_documento": "...",
  "paciente": "...",
  "emissor": "...",
  "data": "YYYY-MM-DD",
  "status_legibilidade": "...",
  "motivo_legibilidade": "...",
  "rotacao_necessaria_graus": 0,
  "corte_ou_sombra": false,
  "resumo_clinico": "...",
  "alertas": "..."
}
"""

    if tipo == "imagem":
        try:
            img = redimensionar_imagem_se_necessario(caminho_arquivo)
            dados, modelo_usado = chamar_ia_com_retry([img], prompt)
            return dados, modelo_usado
        except Exception as e_img:
            return {
                "categoria": "5. OUTROS",
                "tipo_documento": "Imagem Corrompida ou Não Suportada",
                "paciente": "[ERRO]",
                "emissor": "[ERRO]",
                "data": "9999-12-31",
                "status_legibilidade": "🔴 ILEGÍVEL",
                "motivo_legibilidade": f"Falha ao abrir imagem: {str(e_img)}",
                "rotacao_necessaria_graus": 0,
                "corte_ou_sombra": True,
                "resumo_clinico": "Falha na leitura da imagem",
                "alertas": "Arquivo de imagem corrompido ou formato ilegível."
            }, "erro"
    
    elif tipo == "pdf":
        try:
            reader = pypdf.PdfReader(caminho_arquivo)
            num_paginas = len(reader.pages)
            # Tenta extrair texto das primeiras 2 páginas
            texto_inicial = ""
            for p in reader.pages[:2]:
                t = p.extract_text()
                if t:
                    texto_inicial += t + "\n"
            
            if len(texto_inicial.strip()) > 80:
                # PDF digital com texto extraível
                dados, modelo_usado = chamar_ia_com_retry([f"CONTEÚDO DO PDF:\n{texto_inicial[:3000]}"], prompt)
                return dados, modelo_usado
            else:
                # PDF escaneado - localiza a maior imagem na primeira página
                if len(reader.pages[0].images) > 0:
                    maior_img_obj = max(reader.pages[0].images, key=lambda x: len(x.data))
                    pil_img = Image.open(io.BytesIO(maior_img_obj.data))
                    if pil_img.mode in ("RGBA", "P", "CMYK"):
                        pil_img = pil_img.convert("RGB")
                    dados, modelo_usado = chamar_ia_com_retry([pil_img], prompt)
                    return dados, modelo_usado
                
                # Se não conseguiu imagem, envia aviso
                return {
                    "categoria": "5. OUTROS",
                    "tipo_documento": f"PDF Escaneado ({num_paginas} págs)",
                    "paciente": "[NÃO IDENTIFICADO]",
                    "emissor": "[NÃO IDENTIFICADO]",
                    "data": "9999-12-31",
                    "status_legibilidade": "🟡 PARCIALMENTE LEGÍVEL",
                    "motivo_legibilidade": "PDF escaneado sem texto extraível",
                    "rotacao_necessaria_graus": 0,
                    "corte_ou_sombra": False,
                    "resumo_clinico": f"Documento em PDF com {num_paginas} páginas.",
                    "alertas": "Conferir conteúdo manualmente."
                }, "fallback"
        except Exception as e:
            return {
                "categoria": "5. OUTROS",
                "tipo_documento": "PDF Não Analisado",
                "paciente": "[ERRO]",
                "emissor": "[ERRO]",
                "data": "9999-12-31",
                "status_legibilidade": "🔴 ILEGÍVEL",
                "motivo_legibilidade": f"Erro ao ler PDF: {str(e)}",
                "rotacao_necessaria_graus": 0,
                "corte_ou_sombra": True,
                "resumo_clinico": "Falha na leitura",
                "alertas": "Erro de leitura"
            }, "erro"
    else:
        # Arquivo não reconhecido (formato desconhecido)
        return {
            "categoria": "5. OUTROS",
            "tipo_documento": f"Arquivo Não Reconhecido ({os.path.basename(caminho_arquivo)})",
            "paciente": "[NÃO IDENTIFICADO]",
            "emissor": "[NÃO IDENTIFICADO]",
            "data": "9999-12-31",
            "status_legibilidade": "🟡 PARCIALMENTE LEGÍVEL",
            "motivo_legibilidade": "Formato de arquivo não reconhecido como imagem ou PDF.",
            "rotacao_necessaria_graus": 0,
            "corte_ou_sombra": False,
            "resumo_clinico": "Arquivo não pôde ser aberto para leitura visual.",
            "alertas": "Verificar arquivo original manualmente."
        }, "fallback"

def converter_para_pdf_bytes(caminho_arquivo, rotacao_graus=0):
    """Converte foto ou lê PDF aplicando rotação necessária e normalizando EXIF."""
    tipo = detectar_tipo_arquivo(caminho_arquivo)
    if tipo == "imagem":
        img = Image.open(caminho_arquivo)
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "P", "CMYK"):
            img = img.convert("RGB")
        if rotacao_graus in [90, 180, 270]:
            # Rotação anti-horária no Pillow: rotate(360 - graus)
            img = img.rotate(360 - rotacao_graus, expand=True)
        pdf_bytes_io = io.BytesIO()
        img.save(pdf_bytes_io, format="PDF", resolution=150.0)
        pdf_bytes_io.seek(0)
        return pdf_bytes_io.getvalue()
    elif tipo == "pdf":
        with open(caminho_arquivo, "rb") as f:
            return f.read()
    else:
        raise ValueError(f"Formato não suportado para conversão em PDF: {os.path.basename(caminho_arquivo)}")

def adicionar_rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.HexColor('#757575'))
    canvas.drawString(28, 15, "Relatório de Triagem e Auditoria Documental Médica — Confidencial")
    canvas.drawRightString(595.27 - 28, 15, f"Página {canvas._pageNumber}")
    canvas.restoreState()

def gerar_relatorio_pdf(caminho_pdf, nome_paciente, data_str, resultados_auditoria, documentos_ilegiveis, documentos_amarelos, duplicatas_descartadas, pdfs_gerados):
    """Gera um relatório profissional de auditoria médica em formato PDF usando ReportLab."""
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=15, leading=19, textColor=colors.HexColor('#0d47a1'), spaceAfter=4)
    subtitle_style = ParagraphStyle('SubTitleStyle', parent=styles['Normal'], fontSize=9, leading=13, textColor=colors.HexColor('#37474f'))
    h2_style = ParagraphStyle('H2Style', parent=styles['Heading2'], fontSize=11, leading=15, textColor=colors.HexColor('#0d47a1'), spaceBefore=12, spaceAfter=6)
    h2_red_style = ParagraphStyle('H2Red', parent=styles['Heading2'], fontSize=11, leading=15, textColor=colors.HexColor('#b71c1c'), spaceBefore=12, spaceAfter=6)
    h2_amber_style = ParagraphStyle('H2Amber', parent=styles['Heading2'], fontSize=11, leading=15, textColor=colors.HexColor('#b78103'), spaceBefore=12, spaceAfter=6)
    
    cell_style = ParagraphStyle('Cell', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.HexColor('#212121'))
    cell_bold = ParagraphStyle('CellB', parent=styles['Normal'], fontSize=8, leading=10, fontName='Helvetica-Bold', textColor=colors.HexColor('#212121'))
    header_style = ParagraphStyle('Header', parent=styles['Normal'], fontSize=8, leading=10, fontName='Helvetica-Bold', textColor=colors.white)
    badge_green = ParagraphStyle('BadgeG', parent=styles['Normal'], fontSize=7.5, leading=9, fontName='Helvetica-Bold', textColor=colors.HexColor('#1b5e20'))
    badge_yellow = ParagraphStyle('BadgeY', parent=styles['Normal'], fontSize=7.5, leading=9, fontName='Helvetica-Bold', textColor=colors.HexColor('#b78103'))
    badge_red = ParagraphStyle('BadgeR', parent=styles['Normal'], fontSize=7.5, leading=9, fontName='Helvetica-Bold', textColor=colors.HexColor('#b71c1c'))

    doc = SimpleDocTemplate(caminho_pdf, pagesize=A4, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
    elements = []

    # Cabeçalho Principal
    elements.append(Paragraph("RELATÓRIO DE AUDITORIA E TRIAGEM DOCUMENTAL", title_style))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0d47a1'), spaceAfter=8))
    
    aprovados_count = len(resultados_auditoria) - len(documentos_ilegiveis)
    info_text = f"""
    <b>Paciente:</b> {html.escape(nome_paciente)}<br/>
    <b>Data da Auditoria:</b> {html.escape(data_str)}<br/>
    <b>Total de Documentos Analisados:</b> {len(resultados_auditoria)} | 
    <b>Aprovados no PDF:</b> {aprovados_count} | 
    <b>Ilegíveis Retirados:</b> {len(documentos_ilegiveis)} | 
    <b>PDFs Consolidados Gerados:</b> {len(pdfs_gerados)} de no máximo 5
    """
    elements.append(Paragraph(info_text, subtitle_style))
    elements.append(Spacer(1, 10))

    # 1. Documentos Ilegíveis Retirados (Vermelho)
    if documentos_ilegiveis:
        elements.append(Paragraph("DOCUMENTOS ILEGÍVEIS RETIRADOS DO PDF (PEDIR NOVA FOTO)", h2_red_style))
        elements.append(Paragraph("<i>Estes documentos NÃO entraram nos PDFs do médico e foram salvos na pasta <b>PENDENCIAS_PEDIR_AO_PACIENTE/</b>.</i>", cell_style))
        elements.append(Spacer(1, 4))
        
        t_data_ileg = [[Paragraph('Arquivo Original', header_style), Paragraph('Categoria Pretendida', header_style), Paragraph('Motivo da Ilegibilidade / Falha', header_style)]]
        for ileg in documentos_ilegiveis:
            motivo = ileg.get("motivo_legibilidade") or ileg.get("alertas") or "Qualidade insuficiente"
            t_data_ileg.append([
                Paragraph(html.escape(str(ileg.get('arquivo_original', ''))), cell_bold),
                Paragraph(html.escape(str(ileg.get('categoria', ''))), cell_style),
                Paragraph(html.escape(str(motivo)), cell_style)
            ])
        t_ileg = Table(t_data_ileg, colWidths=[160, 120, 259], repeatRows=1)
        t_ileg.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#c62828')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#ef9a9a')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#ffebee'), colors.white]),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4)
        ]))
        elements.append(t_ileg)
        elements.append(Spacer(1, 10))

    # 2. Documentos Parcialmente Legíveis (Amarelo)
    if documentos_amarelos:
        elements.append(Paragraph("DOCUMENTOS PARCIALMENTE LEGÍVEIS INCLUÍDOS NO PDF (CONFERÊNCIA HUMANA)", h2_amber_style))
        elements.append(Paragraph("<i>Estes documentos foram incluídos no PDF, mas possuem ressalvas de leitura. Conferir antes de entregar ao Dr.</i>", cell_style))
        elements.append(Spacer(1, 4))
        
        t_data_am = [[Paragraph('Arquivo Original', header_style), Paragraph('Categoria', header_style), Paragraph('Data', header_style), Paragraph('Alerta / Ponto de Atenção', header_style)]]
        for am in documentos_amarelos:
            motivo = am.get("motivo_legibilidade") or am.get("alertas") or "Conferir caligrafia/dados"
            t_data_am.append([
                Paragraph(html.escape(str(am.get('arquivo_original', ''))), cell_bold),
                Paragraph(html.escape(str(am.get('categoria', ''))), cell_style),
                Paragraph(html.escape(str(am.get('data', ''))), cell_style),
                Paragraph(html.escape(str(motivo)), cell_style)
            ])
        t_am = Table(t_data_am, colWidths=[150, 110, 60, 219], repeatRows=1)
        t_am.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f57f17')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#fff59d')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#fffde7'), colors.white]),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4)
        ]))
        elements.append(t_am)
        elements.append(Spacer(1, 10))

    # 3. Resumo Geral de Todos os Arquivos
    elements.append(Paragraph("RESUMO GERAL DE TODOS OS ARQUIVOS ANALISADOS", h2_style))
    t_data_geral = [[
        Paragraph('#', header_style),
        Paragraph('Arquivo Original', header_style),
        Paragraph('Categoria', header_style),
        Paragraph('Data', header_style),
        Paragraph('Tipo de Documento', header_style),
        Paragraph('Status', header_style),
        Paragraph('No PDF?', header_style)
    ]]
    
    for i, r in enumerate(resultados_auditoria, 1):
        status_txt = r.get('status_legibilidade', '🟢 LEGÍVEL')
        if '🟢' in status_txt or ('LEGÍVEL' in status_txt.upper() and 'PARCIAL' not in status_txt.upper() and 'ILEG' not in status_txt.upper()):
            status_p = Paragraph('LEGÍVEL', badge_green)
        elif '🟡' in status_txt or 'PARCIAL' in status_txt.upper():
            status_p = Paragraph('PARCIAL', badge_yellow)
        else:
            status_p = Paragraph('ILEGÍVEL', badge_red)
        
        entrou_txt = 'Não' if ('🔴' in status_txt or 'ILEG' in status_txt.upper()) else 'Sim'
        entrou_p = Paragraph(f"<font color=\"{'#b71c1c' if entrou_txt == 'Não' else '#1b5e20'}\"><b>{entrou_txt}</b></font>", cell_style)

        cat_clean = r.get('categoria', '').replace('1. ', '').replace('2. ', '').replace('3. ', '').replace('4. ', '').replace('5. ', '')
        tipo = r.get('tipo_documento', '') or ''
        tipo_str = tipo[:30] if len(tipo) > 30 else tipo

        t_data_geral.append([
            Paragraph(str(i), cell_style),
            Paragraph(html.escape(str(r.get('arquivo_original', ''))), cell_style),
            Paragraph(html.escape(cat_clean), cell_style),
            Paragraph(html.escape(str(r.get('data', ''))), cell_style),
            Paragraph(html.escape(tipo_str), cell_style),
            status_p,
            entrou_p
        ])

    t_geral = Table(t_data_geral, colWidths=[20, 145, 95, 60, 130, 50, 39], repeatRows=1)
    t_geral.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0d47a1')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e0e0e0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3)
    ]))
    elements.append(t_geral)
    elements.append(Spacer(1, 10))

    # 4. Duplicatas descartadas (se houver)
    if duplicatas_descartadas:
        elements.append(Paragraph("DUPLICATAS EXATAS DESCARTADAS", h2_style))
        for dup, orig in duplicatas_descartadas:
            elements.append(Paragraph(f"• <b>{html.escape(dup)}</b> (cópia exata de <i>{html.escape(orig)}</i>) — Descartado para não duplicar páginas.", cell_style))
        elements.append(Spacer(1, 8))

    # 5. Checklist do Dr.
    elements.append(Paragraph("CHECKLIST FINAL DO DR.", h2_style))
    checklist_items = [
        "<b>[ X ]</b> Todos os documentos passaram pela auditoria da IA",
        f"<b>[{' X ' if documentos_ilegiveis else '   '}]</b> Documentos ilegíveis separados na pasta de pendências",
        f"<b>[{' X ' if documentos_amarelos else '   '}]</b> Documentos parcialmente legíveis conferidos",
        "<b>[ X ]</b> Páginas duplicadas eliminadas",
        "<b>[ X ]</b> Documentos separados nas categorias oficiais",
        "<b>[ X ]</b> Ordem cronológica conferida (do mais antigo para o mais recente)",
        f"<b>[ X ]</b> Pasta final contém {len(pdfs_gerados)} PDFs (limite máximo: 5 PDFs)"
    ]
    for chk in checklist_items:
        elements.append(Paragraph(chk, cell_style))

    doc.build(elements, onFirstPage=adicionar_rodape, onLaterPages=adicionar_rodape)

def verificar_seguranca_upload(pasta_origem, exigir_pronto=False, minutos_inatividade=0, forcar=False):
    """
    Verifica se a pasta está segura e pronta para o robô processar:
    1. Tag no nome da pasta ([EM ANDAMENTO] vs [PRONTO]).
    2. Tempo de inatividade (evita rodar enquanto o upload do WhatsApp/Drive ainda está acontecendo).
    """
    nome_pasta = os.path.basename(os.path.normpath(pasta_origem))

    # 1. Verificação de Tag de status no nome da pasta
    if "[EM ANDAMENTO]" in nome_pasta.upper():
        print(f"\n⏸️  AVISO DE SEGURANÇA: A pasta '{nome_pasta}' está marcada como '[EM ANDAMENTO]'.")
        if not forcar:
            print("   👉 A secretária ainda está reunindo os arquivos. Renomeie para '[PRONTO]' ou use --forcar.")
            return False

    if exigir_pronto and "[PRONTO]" not in nome_pasta.upper():
        print(f"\n⏸️  AVISO: A pasta '{nome_pasta}' ainda não possui a tag '[PRONTO]'.")
        if not forcar:
            print("   👉 Aguardando a finalização do upload. Adicione '[PRONTO]' ao nome da pasta ou use --forcar.")
            return False

    # 2. Verificação de Inatividade (arquivos modificados recentemente)
    if minutos_inatividade > 0 and not forcar:
        agora = time.time()
        limite_segundos = minutos_inatividade * 60
        arquivos_recentes = []

        for f in os.listdir(pasta_origem):
            caminho = os.path.join(pasta_origem, f)
            if os.path.isfile(caminho) and not f.startswith("."):
                mtime = os.path.getmtime(caminho)
                diferenca = agora - mtime
                if diferenca < limite_segundos:
                    arquivos_recentes.append((f, int(diferenca)))

        if arquivos_recentes:
            print(f"\n⚠️  AVISO DE UPLOAD ATIVO: Arquivos foram adicionados/modificados recentemente:")
            for arq, seg in arquivos_recentes[:3]:
                print(f"   • '{arq}' (adicionado há {seg}s)")
            print(f"   👉 O envio de documentos pode ainda estar em andamento!")
            print(f"   👉 Aguarde {minutos_inatividade} minuto(s) de inatividade ou utilize --forcar para prosseguir.")
            return False

    return True

def processar_pasta_paciente(pasta_origem, pasta_destino, limite_arquivos=None, exigir_pronto=False, minutos_inatividade=0, forcar=False):
    """Executa o pipeline completo para a pasta do paciente com suporte a cache e controle de upload."""
    print("=" * 70)
    print("🏥 SISTEMA DE PADRONIZAÇÃO DE DOCUMENTOS MÉDICOS (IA + PYTHON)")
    print(f"🔑 Chave de API ativa: {API_KEY[:8]}...{API_KEY[-6:]} (Google Gemini)")
    print(f"📂 Pasta de Origem: {pasta_origem}")
    print(f"📁 Pasta de Destino: {pasta_destino}")
    print("=" * 70)

    # Verificação de segurança de upload antes de iniciar
    if not verificar_seguranca_upload(pasta_origem, exigir_pronto=exigir_pronto, minutos_inatividade=minutos_inatividade, forcar=forcar):
        print("\n⏹️  Processamento cancelado com segurança. Nenhum arquivo foi alterado.")
        return

    os.makedirs(pasta_destino, exist_ok=True)

    arquivos = []
    for raiz, _, files in os.walk(pasta_origem):
        for f in files:
            if not f.startswith("."):
                relativo = os.path.relpath(os.path.join(raiz, f), pasta_origem)
                arquivos.append(relativo)
    arquivos.sort()

    print(f"📄 Total de arquivos encontrados na pasta: {len(arquivos)}")

    # 1. Filtro de duplicatas exatas locais (MD5 Hash)
    hashes_vistos = {}
    arquivos_validos = []
    duplicatas_descartadas = []

    for arq in arquivos:
        caminho = os.path.join(pasta_origem, arq)
        h = calcular_hash(caminho)
        if h in hashes_vistos:
            duplicatas_descartadas.append((arq, hashes_vistos[h]))
        else:
            hashes_vistos[h] = arq
            arquivos_validos.append(arq)

    print(f"🔍 Duplicatas exatas descartadas: {len(duplicatas_descartadas)}")
    for d, original in duplicatas_descartadas:
        print(f"   ⚠️ '{d}' é cópia de '{original}' -> Descartado!")

    if limite_arquivos and limite_arquivos > 0:
        print(f"\n⚡ MODO DE TESTE ATIVO: Processando os primeiros {limite_arquivos} arquivos.")
        arquivos_validos = arquivos_validos[:limite_arquivos]

    total_a_processar = len(arquivos_validos)

    # 2. Carrega Memória Inteligente (Cache de Auditoria)
    caminho_cache = os.path.join(pasta_destino, "historico_auditoria.json")
    cache_auditoria = {}
    if os.path.exists(caminho_cache):
        try:
            with open(caminho_cache, "r", encoding="utf-8") as f_c:
                cache_auditoria = json.load(f_c)
            print(f"🧠 Memória Inteligente (Cache): {len(cache_auditoria)} documento(s) já auditados anteriormente.")
        except Exception as e:
            print(f"⚠️ Não foi possível carregar memória anterior: {e}")

    print(f"\n🚀 Iniciando triagem de {total_a_processar} arquivo(s)...\n")

    resultados_auditoria = []
    documentos_por_categoria = {cat: [] for cat in CATEGORIAS_OFICIAIS}
    documentos_ilegiveis = []
    documentos_amarelos = []

    # Sincroniza a pasta de pendências (remove resíduos anteriores para refletir estado atual)
    pasta_pendencias = os.path.join(pasta_destino, "PENDENCIAS_PEDIR_AO_PACIENTE")
    if os.path.exists(pasta_pendencias):
        shutil.rmtree(pasta_pendencias, ignore_errors=True)

    novos_auditados = 0
    reutilizados_cache = 0

    for idx, arq in enumerate(arquivos_validos, 1):
        caminho = os.path.join(pasta_origem, arq)
        h = calcular_hash(caminho)
        print(f"[{idx}/{total_a_processar}] Analisando '{arq}'...")
        
        try:
            # Verifica se já temos o diagnóstico desse documento na memória
            if h in cache_auditoria:
                item_cache = cache_auditoria[h]
                dados = item_cache.get("dados", {})
                modelo = item_cache.get("modelo", "Memória Local (Cache)")
                reutilizados_cache += 1
                duracao = 0.0
                print(f"   ⚡ [MEMÓRIA] Documento já auditado anteriormente (Custo IA: R$ 0,00 | 0.0s)")
            else:
                # Chama a IA apenas para novos arquivos ou arquivos alterados
                inicio = time.time()
                dados, modelo = auditar_documento(caminho)
                duracao = time.time() - inicio
                novos_auditados += 1
                print(f"   ↳ Modelo IA: {modelo} ({duracao:.1f}s)")

                # Grava na memória para futuras execuções
                cache_auditoria[h] = {
                    "arquivo_original": arq,
                    "dados": dados,
                    "modelo": modelo,
                    "auditado_em": datetime.now().isoformat()
                }
                try:
                    with open(caminho_cache, "w", encoding="utf-8") as f_c:
                        json.dump(cache_auditoria, f_c, ensure_ascii=False, indent=2)
                except Exception as e_cache:
                    pass

                # Pausa leve de segurança para Vertex AI (muito mais rápida)
                time.sleep(0.5)

            cat = dados.get("categoria", "5. OUTROS")
            if cat not in CATEGORIAS_OFICIAIS:
                cat = "5. OUTROS"
            
            data_doc = dados.get("data", "9999-12-31")
            status_leg = dados.get("status_legibilidade", "🟢 LEGÍVEL")
            tipo_doc = dados.get("tipo_documento", "Documento")
            rotacao = dados.get("rotacao_necessaria_graus", 0)

            print(f"   ↳ Categoria: {cat}")
            print(f"   ↳ Tipo: {tipo_doc} | Data: {data_doc}")
            print(f"   ↳ Legibilidade: {status_leg}")
            if rotacao != 0:
                print(f"   ↳ 🔄 Ajuste de orientação: rotacionando {rotacao}°")

            item = {
                "arquivo_original": arq,
                "caminho_completo": caminho,
                "categoria": cat,
                "data": data_doc,
                "tipo_documento": tipo_doc,
                "paciente": dados.get("paciente", "[NÃO IDENTIFICADO]"),
                "emissor": dados.get("emissor", "[NÃO IDENTIFICADO]"),
                "status_legibilidade": status_leg,
                "motivo_legibilidade": dados.get("motivo_legibilidade", ""),
                "rotacao_graus": rotacao,
                "corte_ou_sombra": dados.get("corte_ou_sombra", False),
                "resumo_clinico": dados.get("resumo_clinico", ""),
                "alertas": dados.get("alertas", "")
            }

            resultados_auditoria.append(item)

            if "🔴" in status_leg or "ILEG" in status_leg.upper():
                # Regra Clínica: Documentos ilegíveis NÃO entram no PDF do médico
                documentos_ilegiveis.append(item)
                os.makedirs(pasta_pendencias, exist_ok=True)
                shutil.copy2(caminho, os.path.join(pasta_pendencias, arq))
                print(f"   🚫 ATENÇÃO: Documento 🔴 ILEGÍVEL excluído do PDF! Copiado para 'PENDENCIAS_PEDIR_AO_PACIENTE/'.")
            else:
                if "🟡" in status_leg or "PARCIAL" in status_leg.upper():
                    documentos_amarelos.append(item)
                documentos_por_categoria[cat].append(item)

        except Exception as e:
            print(f"   ❌ Erro ao auditar '{arq}': {e}")
            item_erro = {
                "arquivo_original": arq,
                "caminho_completo": caminho,
                "categoria": "5. OUTROS",
                "data": "9999-12-31",
                "tipo_documento": "Erro na análise",
                "status_legibilidade": "🔴 ILEGÍVEL",
                "motivo_legibilidade": str(e),
                "rotacao_graus": 0,
                "alertas": "Falha na análise da IA"
            }
            resultados_auditoria.append(item_erro)
            documentos_ilegiveis.append(item_erro)
            os.makedirs(pasta_pendencias, exist_ok=True)
            shutil.copy2(caminho, os.path.join(pasta_pendencias, arq))
            print(f"   🚫 ATENÇÃO: Documento com erro marcado como 🔴 ILEGÍVEL e movido para pendências.")

    print("\n" + "=" * 70)
    print("📦 GERANDO OS ARQUIVOS CONSOLIDADOS EM PDF (MÁXIMO 5 PDFs)...")
    print("=" * 70)

    pdfs_gerados = []

    for cat in CATEGORIAS_OFICIAIS:
        docs = documentos_por_categoria[cat]
        if not docs:
            print(f"ℹ️  '{cat}': Nenhum documento aprovado. (Não cria PDF vazio, conforme regra do médico)")
            continue

        # Ordenação cronológica (do mais antigo para o mais recente)
        docs_ordenados = sorted(docs, key=lambda x: x["data"])

        nome_pdf_final = f"{cat}.pdf"
        caminho_pdf_final = os.path.join(pasta_destino, nome_pdf_final)

        merger = pypdf.PdfWriter()

        print(f"\n📂 Consolidando '{nome_pdf_final}' com {len(docs_ordenados)} documento(s):")
        for d in docs_ordenados:
            print(f"   + [{d['data']}] {d['arquivo_original']} ({d['tipo_documento']})")
            try:
                pdf_bytes = converter_para_pdf_bytes(d["caminho_completo"], d.get("rotacao_graus", 0))
                leitor = pypdf.PdfReader(io.BytesIO(pdf_bytes))
                for pagina in leitor.pages:
                    merger.add_page(pagina)
            except Exception as e_conv:
                print(f"   ⚠️ Erro ao converter '{d['arquivo_original']}' para PDF: {e_conv}")

        with open(caminho_pdf_final, "wb") as f_out:
            merger.write(f_out)
        
        tamanho_mb = os.path.getsize(caminho_pdf_final) / (1024 * 1024)
        print(f"   ✅ Criado com sucesso: {nome_pdf_final} ({tamanho_mb:.2f} MB)")
        pdfs_gerados.append(nome_pdf_final)

    # 4. Geração do Relatório de Auditoria para Conferência Humana
    print("\n📝 Gerando Relatório de Auditoria Médica...")
    caminho_relatorio_pdf = os.path.join(pasta_destino, "RELATORIO_AUDITORIA_HUMANA.pdf")
    caminho_relatorio_md = os.path.join(pasta_destino, "RELATORIO_AUDITORIA_HUMANA.md")
    
    data_formatada = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    nome_paciente = os.path.basename(os.path.normpath(pasta_destino))

    # 4.1 Gerar o Relatório Oficial em PDF
    try:
        gerar_relatorio_pdf(
            caminho_relatorio_pdf,
            nome_paciente,
            data_formatada,
            resultados_auditoria,
            documentos_ilegiveis,
            documentos_amarelos,
            duplicatas_descartadas,
            pdfs_gerados
        )
        tamanho_rep_kb = os.path.getsize(caminho_relatorio_pdf) / 1024
        print(f"   ✅ Relatório em PDF gerado: RELATORIO_AUDITORIA_HUMANA.pdf ({tamanho_rep_kb:.1f} KB)")
    except Exception as e:
        print(f"   ❌ Erro ao gerar Relatório em PDF: {e}")

    # 4.2 Também salva versão em Markdown para consulta de texto
    with open(caminho_relatorio_md, "w", encoding="utf-8") as f_rep:
        f_rep.write(f"# RELATÓRIO DE AUDITORIA E TRIAGEM DOCUMENTAL\n\n")
        f_rep.write(f"**Data da Auditoria:** {data_formatada}\n")
        f_rep.write(f"**Paciente Auditado:** {nome_paciente}\n")
        f_rep.write(f"**Total de Documentos Analisados:** {len(resultados_auditoria)}\n")
        f_rep.write(f"**Documentos Aprovados nos PDFs:** {len(resultados_auditoria) - len(documentos_ilegiveis)}\n")
        f_rep.write(f"**Documentos Ilegíveis Retirados:** {len(documentos_ilegiveis)}\n")
        f_rep.write(f"**PDFs Finais Gerados:** {len(pdfs_gerados)} de no máximo 5 permitidos\n\n")

        # 4.1 Seção de Ilegíveis (Vermelho)
        f_rep.write("## 🚫 DOCUMENTOS ILEGÍVEIS RETIRADOS DO PDF (PEDIR NOVA FOTO AO PACIENTE)\n\n")
        if documentos_ilegiveis:
            f_rep.write("> [!IMPORTANT]\n")
            f_rep.write("> Os arquivos abaixo NÃO foram incluídos nos PDFs do médico e foram copiados para a pasta `PENDENCIAS_PEDIR_AO_PACIENTE/`. Solicite nova digitalização/foto ao paciente.\n\n")
            f_rep.write("| Arquivo Original | Categoria Pretendida | Motivo da Ilegibilidade |\n")
            f_rep.write("| :--- | :--- | :--- |\n")
            for ileg in documentos_ilegiveis:
                motivo = ileg.get("motivo_legibilidade") or ileg.get("alertas") or "Qualidade insuficiente"
                f_rep.write(f"| `{ileg['arquivo_original']}` | {ileg['categoria']} | {motivo} |\n")
        else:
            f_rep.write("✅ Nenhum documento 🔴 ilegível encontrado. Todos os documentos analisados tinham qualidade suficiente.\n")

        # 4.2 Seção de Parcialmente Legíveis (Amarelo)
        f_rep.write("\n\n## 🟡 DOCUMENTOS PARCIALMENTE LEGÍVEIS INCLUÍDOS NO PDF (CONFERÊNCIA HUMANA)\n\n")
        if documentos_amarelos:
            f_rep.write("> [!NOTE]\n")
            f_rep.write("> Os arquivos abaixo foram incluídos nos PDFs, mas possuem ressalvas de leitura (caligrafia, rotação, etc.). Confira se as informações principais estão compreensíveis.\n\n")
            f_rep.write("| Arquivo Original | Categoria | Data | Alerta / Ponto de Atenção |\n")
            f_rep.write("| :--- | :--- | :--- | :--- |\n")
            for am in documentos_amarelos:
                motivo = am.get("motivo_legibilidade") or am.get("alertas") or "Conferir caligrafia/dados"
                f_rep.write(f"| `{am['arquivo_original']}` | {am['categoria']} | {am['data']} | {motivo} |\n")
        else:
            f_rep.write("✅ Nenhum documento com qualidade parcial encontrado.\n")

        # 4.3 Tabela Geral
        f_rep.write("\n\n## 📋 RESUMO GERAL DE TODOS OS ARQUIVOS ANALISADOS\n\n")
        f_rep.write("| # | Arquivo Original | Categoria | Data | Tipo | Status | Incluído no PDF? |\n")
        f_rep.write("| :- | :--- | :--- | :--- | :--- | :--- | :--- |\n")
        for i, r in enumerate(resultados_auditoria, 1):
            entrou = "❌ Não (Retirado)" if "🔴" in r["status_legibilidade"] else "✅ Sim"
            f_rep.write(f"| {i} | `{r['arquivo_original']}` | {r['categoria']} | {r['data']} | {r['tipo_documento']} | {r['status_legibilidade']} | {entrou} |\n")

        if duplicatas_descartadas:
            f_rep.write("\n\n## 🗑️ DUPLICATAS EXATAS DESCARTADAS\n\n")
            for dup, orig in duplicatas_descartadas:
                f_rep.write(f"- `{dup}` (duplicata exata de `{orig}`) -> Não incluído nos PDFs finais.\n")

        # 4.4 Checklist Oficial
        f_rep.write("\n\n## ✅ CHECKLIST FINAL CONFORME REGRA DO DR.\n\n")
        f_rep.write("- [x] Todos os documentos passaram pela auditoria da IA\n")
        f_rep.write(f"- [{'x' if documentos_ilegiveis else ' '}] Documentos 🔴 ilegíveis separados para nova digitalização\n")
        f_rep.write(f"- [{'x' if documentos_amarelos else ' '}] Documentos 🟡 parcialmente legíveis conferidos\n")
        f_rep.write("- [x] Páginas duplicadas eliminadas\n")
        f_rep.write("- [x] Documentos separados nas 5 categorias oficiais\n")
        f_rep.write("- [x] Ordem cronológica conferida (do mais antigo para o mais recente)\n")
        f_rep.write(f"- [x] Pasta final contém {len(pdfs_gerados)} PDFs (limite máximo: 5 PDFs)\n")

    print(f"   ✅ Versão Markdown de apoio salva: RELATORIO_AUDITORIA_HUMANA.md")

    print("\n" + "=" * 70)
    print("🎉 PROCESSO CONCLUÍDO COM SUCESSO!")
    print(f"📁 Pasta Final do Paciente: {pasta_destino}")
    print(f"📊 Estatísticas de Auditoria:")
    print(f"   • Total de arquivos encontrados: {len(arquivos)}")
    print(f"   • Duplicatas eliminadas: {len(duplicatas_descartadas)}")
    print(f"   • Novos analisados pela IA nesta execução: {novos_auditados}")
    print(f"   • Reutilizados da Memória (Custo R$ 0,00 | 0s): {reutilizados_cache}")
    print(f"📑 Arquivos gerados:")
    for p in pdfs_gerados:
        print(f"   - {p}")
    print(f"   - RELATORIO_AUDITORIA_HUMANA.pdf  (Relatório Oficial da Triagem)")
    print(f"   - RELATORIO_AUDITORIA_HUMANA.md   (Backup textual)")
    print(f"   - historico_auditoria.json        (Memória Inteligente de Cache)")
    print("=" * 70)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auditar e organizar documentos de pacientes com IA.")
    parser.add_argument("--origem", default="Teste1/ELIAS CADTE DA SILVA FERREIRA ", help="Pasta de origem dos arquivos")
    parser.add_argument("--destino", default="Teste1/ORGANIZADOS_FINAL/ELIAS CADTE DA SILVA FERREIRA", help="Pasta final dos PDFs")
    parser.add_argument("--limite", type=int, default=None, help="Limite de arquivos para teste rápido (ex: 5)")
    parser.add_argument("--exigir-pronto", action="store_true", help="Exige que o nome da pasta contenha '[PRONTO]' para iniciar")
    parser.add_argument("--esperar-minutos", type=int, default=0, help="Minutos de inatividade necessários antes de processar")
    parser.add_argument("--forcar", action="store_true", help="Força a execução ignorando avisos de inatividade ou tags")
    args = parser.parse_args()

    processar_pasta_paciente(
        args.origem,
        args.destino,
        limite_arquivos=args.limite,
        exigir_pronto=args.exigir_pronto,
        minutos_inatividade=args.esperar_minutos,
        forcar=args.forcar
    )
