#!/usr/bin/env python3
"""
🏛️ HERMES — ARQUIVISTA CLÍNICO E BIBLIOTECONÔMICO (CSOAM)
Agente de Inteligência Artificial para Curadoria, Catalogação,
Auditoria de Integridade e Consolidação de Documentos de Saúde.
"""

import os
import sys
import json
import time
import hashlib
import io
import shutil
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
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

from hermes_memoria import HermesMemoria
from boitata_agente import BoitataVisual
from thoth_agente import ThothEscriba

# 1. Carrega configurações e ambiente
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
USE_VERTEXAI = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() in ("true", "1", "yes")
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "hallowed-digit-511020-m4")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

# Categorias oficiais canônicas exigidas pela diretriz médica
CATEGORIAS_OFICIAIS = [
    "1. LAUDOS E RELATÓRIOS",
    "2. RECEITAS MÉDICAS",
    "3. EXAMES",
    "4. INSS",
    "5. OUTROS"
]

# Modelos prioritários compatíveis com Vertex AI e Developer API
MODELOS_PREFERENCIAIS = [
    os.getenv("GEMINI_MODEL"),
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro"
]
MODELOS_PREFERENCIAIS = [m for m in MODELOS_PREFERENCIAIS if m]


def inicializar_cliente_genai():
    """
    Inicializa o cliente do Gemini de forma segura:
    - Na Nuvem / Cloud Run: Conecta via Vertex AI (debita dos créditos do Google Cloud).
    - Local: Faz fallback automático para GEMINI_API_KEY se disponível.
    """
    if USE_VERTEXAI:
        if SERVICE_ACCOUNT_FILE and os.path.exists(SERVICE_ACCOUNT_FILE):
            try:
                from google.oauth2 import service_account
                creds = service_account.Credentials.from_service_account_file(
                    SERVICE_ACCOUNT_FILE,
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
                print(f"🏛️ [Hermes] Conectado ao Vertex AI via Service Account: {SERVICE_ACCOUNT_FILE}")
                return genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION, credentials=creds)
            except Exception as e:
                print(f"⚠️ [Hermes] Aviso na Service Account: {e}")

        try:
            creds, _ = google.auth.default()
            print(f"🏛️ [Hermes] Conectado ao Vertex AI via ADC (Projeto: {PROJECT_ID}, Região: {LOCATION})")
            return genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION, credentials=creds)
        except DefaultCredentialsError:
            if API_KEY:
                print("🔄 [Hermes] Alternando para Gemini Developer API (API Key) local...")
                return genai.Client(api_key=API_KEY)
            else:
                print("⚠️ [Hermes] Credenciais ADC ausentes e sem API Key ativa no momento.")
                return None
        except Exception as e:
            if API_KEY:
                return genai.Client(api_key=API_KEY)
            raise e
    elif API_KEY:
        print("🔑 [Hermes] Conectado via Gemini Developer API (API Key)...")
        return genai.Client(api_key=API_KEY)
    return None


class HermesArquivista:
    """Agente de Curadoria Documental e Catalogação Clínica."""

    def __init__(self, max_workers=4):
        self.max_workers = max_workers
        self.client = inicializar_cliente_genai()
        self.memoria = HermesMemoria()
        self.boitata = BoitataVisual()
        self.thoth = ThothEscriba()

    def detectar_tipo_arquivo(self, caminho_arquivo):
        """
        Inspeção inteligente por bytes mágicos e Pillow:
        Identifica PDFs e imagens mesmo que NÃO tenham extensão (WhatsApp/celular)
        ou estejam em formatos como WEBP, JFIF, BMP, TIFF.
        """
        ext = os.path.splitext(caminho_arquivo)[1].lower()

        # 1. Verifica se é PDF pelo cabeçalho mágico (%PDF)
        try:
            with open(caminho_arquivo, "rb") as f:
                cabecalho = f.read(10)
                if cabecalho.startswith(b"%PDF"):
                    return "pdf"
        except Exception:
            pass

        if ext == ".pdf":
            return "pdf"

        # 2. Tenta abrir como imagem pelo Pillow (lê estrutura binária interna)
        try:
            with Image.open(caminho_arquivo) as img:
                img.verify()
            return "imagem"
        except Exception:
            pass

        # 3. Fallback por extensões conhecidas de imagem
        if ext in [".jpg", ".jpeg", ".png", ".webp", ".jfif", ".bmp", ".tif", ".tiff", ".gif"]:
            return "imagem"

        return "desconhecido"

    def normalizar_imagem(self, caminho_imagem, max_dim=1800):
        """Prepara imagem normalizando rotação EXIF e modos de cor (RGB, CMYK, etc)."""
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

    def converter_para_pdf_bytes(self, caminho_arquivo, rotacao_graus=0):
        """Converte imagem ou lê PDF garantindo conformidade com ReportLab/PyPDF."""
        tipo = self.detectar_tipo_arquivo(caminho_arquivo)
        if tipo == "imagem":
            img = Image.open(caminho_arquivo)
            img = ImageOps.exif_transpose(img)
            if img.mode in ("RGBA", "P", "CMYK"):
                img = img.convert("RGB")
            if rotacao_graus in [90, 180, 270]:
                img = img.rotate(360 - rotacao_graus, expand=True)
            pdf_bytes_io = io.BytesIO()
            img.save(pdf_bytes_io, format="PDF", resolution=150.0)
            pdf_bytes_io.seek(0)
            return pdf_bytes_io.getvalue()
        elif tipo == "pdf":
            reader = pypdf.PdfReader(caminho_arquivo)
            writer = pypdf.PdfWriter()
            for page in reader.pages:
                if rotacao_graus in (90, 180, 270):
                    page.rotate(rotacao_graus)
                writer.add_page(page)
            pdf_bytes_io = io.BytesIO()
            writer.write(pdf_bytes_io)
            pdf_bytes_io.seek(0)
            return pdf_bytes_io.getvalue()
        else:
            raise ValueError(f"Formato não suportado para conversão: {os.path.basename(caminho_arquivo)}")

    def chamar_ia_com_reflexao(self, contents, prompt_text, max_tentativas=4):
        """Chama o modelo com temperatura 0.0 (anti-alucinação) e fallback de modelos."""
        if not self.client:
            raise RuntimeError("Cliente GenAI não inicializado.")

        ultimo_erro = None
        for tentativa in range(1, max_tentativas + 1):
            for modelo in MODELOS_PREFERENCIAIS:
                try:
                    res = self.client.models.generate_content(
                        model=modelo,
                        contents=contents + [prompt_text],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.0  # MÁXIMO RIGOR: Sem criatividade, apenas fatos
                        )
                    )
                    dados = json.loads(res.text)
                    if isinstance(dados, list) and len(dados) > 0:
                        dados = dados[0]
                    return dados, modelo
                except ServerError as e_s:
                    ultimo_erro = e_s
                    time.sleep(1.5 * tentativa)
                    continue
                except ClientError as e_c:
                    ultimo_erro = e_c
                    if "429" in str(e_c) or "RESOURCE_EXHAUSTED" in str(e_c):
                        time.sleep(1.0 * tentativa)
                        continue
                    elif "404" in str(e_c) or "NOT_FOUND" in str(e_c):
                        continue
                    raise e_c
                except Exception as e_out:
                    ultimo_erro = e_out
                    time.sleep(1.5 * tentativa)
                    continue
        raise RuntimeError(f"Hermes não obteve resposta da IA após múltiplas tentativas: {ultimo_erro}")

    def _deduzir_tipo_documento(self, categoria, res_thoth, res_boitata):
        """Atribui denominação documental cirúrgica e técnica."""
        texto_lower = (res_thoth.texto_completo or "").lower()
        if categoria == "1. LAUDOS E RELATÓRIOS":
            if "sabi" in texto_lower:
                return "Laudo Pericial SABI (INSS)"
            if "relatório" in texto_lower or "relatorio" in texto_lower:
                return "Relatório Médico"
            if "atestado" in texto_lower:
                return "Atestado Médico"
            if "sumário de alta" in texto_lower or "sumario de alta" in texto_lower:
                return "Sumário de Alta Hospitalar"
            return "Laudo Médico / Pericial"
        elif categoria == "2. RECEITAS MÉDICAS":
            return "Receituário Médico"
        elif categoria == "3. EXAMES":
            if res_boitata.tipo_visual == "EXAME_DE_IMAGEM":
                return "Exame de Imagem Diagnóstica"
            return "Exame Complementar / Laboratorial"
        elif categoria == "4. INSS":
            if "cnis" in texto_lower:
                return "Extrato CNIS (Cadastro Nacional de Informações Sociais)"
            if "concessão" in texto_lower or "concessao" in texto_lower:
                return "Carta de Concessão de Benefício INSS"
            if "decisão" in texto_lower or "decisao" in texto_lower:
                return "Comunicação de Decisão INSS"
            if "tarefa" in texto_lower or "processo" in texto_lower or "protocolo" in texto_lower:
                return "Processo Administrativo Previdenciário (Meu INSS)"
            if "cat" in texto_lower or "acidente de trabalho" in texto_lower:
                return "Comunicação de Acidente de Trabalho (CAT)"
            if "comprovante" in texto_lower:
                return "Comprovante de Requerimento INSS"
            return "Documento Administrativo Previdenciário"
        else:
            if res_boitata.tipo_visual == "IDENTIFICACAO_PESSOAL":
                return "Documento de Identificação Pessoal (RG/CPF/CNH)"
            if res_boitata.tipo_visual == "FOTOGRAFIA_CLINICA":
                return "Registro Fotográfico Clínico / Hospitalar"
            return "Documento Civil / Administrativo Geral"

    def _arbitrar_consenso(self, res_boitata, res_thoth, caminho_arquivo):
        """
        Hermes atua como Juiz Supremo de Arbitragem entre:
        - Boitatá (🔥): Olho Clínico Visual, Orientação Espacial e Layout
        - Thoth (🪶): Escriba Rigoroso, OCR Cloud Vision e Datas Literais
        """
        cat_boitata = res_boitata.categoria_visual_sugerida
        cat_thoth = res_thoth.categoria_sugerida
        consenso_pleno = (cat_boitata == cat_thoth)
        motivo_arbitragem = ""

        # 1. Rotação Espacial (Soberania do Boitatá)
        rotacao = res_boitata.rotacao_necessaria_graus

        # 2. Legibilidade e Cortes
        if res_boitata.tipo_visual == "FOTOGRAFIA_CLINICA":
            status_leg = res_boitata.status_legibilidade
            motivo_leg = res_boitata.descricao_visual or "Fotografia clínica de paciente/procedimento legível"
        elif res_boitata.tipo_visual == "EXAME_DE_IMAGEM":
            status_leg = res_boitata.status_legibilidade
            motivo_leg = "Exame de imagem (radiológica/tomográfica) com contraste visível"
        else:
            if res_thoth.tamanho_caracteres >= 80:
                status_leg = "🟢 LEGÍVEL"
                motivo_leg = f"Texto legível ({res_thoth.tamanho_caracteres} caracteres transcritos com precisão)"
            elif res_thoth.tamanho_caracteres >= 25:
                status_leg = "🟡 PARCIALMENTE LEGÍVEL"
                motivo_leg = "Texto parcialmente legível ou caligrafia difícil"
            else:
                if res_boitata.status_legibilidade == "🔴 ILEGÍVEL" or res_boitata.qualidade_visual in ("EMBACADO", "CORTE_MARGEM"):
                    status_leg = "🔴 ILEGÍVEL"
                    motivo_leg = res_boitata.alerta_qualidade or "Documento excessivamente escuro, borrado ou cortado na margem"
                else:
                    status_leg = "🟡 PARCIALMENTE LEGÍVEL"
                    motivo_leg = "Pouco texto identificado pelo OCR na resolução fornecida"

        corte_sombra = (res_boitata.qualidade_visual in ("CORTE_MARGEM", "SOMBRA_CELULAR"))

        # 3. Data Oficial (Soberania do Thoth via Cloud Vision literal)
        data_oficial = res_thoth.data_oficial or "9999-12-31"

        # 4. Classificação Taxonômica da CSOAM
        nome_arq_lower = os.path.basename(caminho_arquivo).lower()
        texto_lower = (res_thoth.texto_completo or "").lower()

        termos_inss_doc = [
            "portal de atendimento inss", "informações da tarefa", "informacoes da tarefa",
            "protocolo de requerimento", "comunicação de acidente de trabalho",
            "comunicacao de acidente de trabalho", "cadastro nacional de informações sociais",
            "cadastro nacional de informacoes sociais", "extrato previdenciário",
            "extrato previdenciario", "comprovante de requerimento"
        ]
        eh_processo_ou_adm_inss = (
            nome_arq_lower.startswith("processo-") or
            "processo-" in nome_arq_lower or
            "comprovante" in nome_arq_lower or
            nome_arq_lower.startswith("cat") or
            "cat " in nome_arq_lower or
            "extrato" in nome_arq_lower or
            "cnis" in nome_arq_lower or
            "carta-concessao" in nome_arq_lower or
            "resultado-de-pericia" in nome_arq_lower or
            any(t in texto_lower for t in termos_inss_doc)
        )

        tem_termos_laudo = bool(res_thoth.gatilhos_laudo or res_thoth.cids)

        if consenso_pleno:
            cat_final = cat_thoth
            motivo_arbitragem = "Consenso unânime entre inspeção visual (Boitatá) e extração OCR (Thoth)."
        else:
            if res_boitata.tipo_visual == "FOTOGRAFIA_CLINICA":
                cat_final = "5. OUTROS"
                motivo_arbitragem = "Boitatá identificou registro fotográfico clínico/hospitalar (preservado em Outros)."
            elif res_boitata.tipo_visual == "EXAME_DE_IMAGEM":
                cat_final = "3. EXAMES"
                motivo_arbitragem = "Boitatá identificou exame de imagem (raio-X, ultrassom, tomografia)."
            elif eh_processo_ou_adm_inss or (res_boitata.categoria_visual_sugerida == "4. INSS" and not any(k in nome_arq_lower for k in ["laudo", "atestado", "exame", "receita"])):
                cat_final = "4. INSS"
                motivo_arbitragem = "Processo administrativo ou documento oficial da Previdência Social (INSS)."
            elif tem_termos_laudo or (cat_thoth == "1. LAUDOS E RELATÓRIOS"):
                cat_final = "1. LAUDOS E RELATÓRIOS"
                termos_str = ", ".join(res_thoth.gatilhos_laudo[:3] + res_thoth.cids[:2])
                motivo_arbitragem = f"Thoth detectou termos de incapacidade/laudo ou CID ({termos_str}). Prevalece Laudos e Relatórios."
            elif res_thoth.gatilhos_receita or (cat_thoth == "2. RECEITAS MÉDICAS"):
                cat_final = "2. RECEITAS MÉDICAS"
                motivo_arbitragem = "Thoth detectou prescrição de medicamentos e posologia."
            elif res_thoth.gatilhos_inss or (cat_thoth == "4. INSS"):
                cat_final = "4. INSS"
                motivo_arbitragem = "Documento administrativo do INSS sem avaliação clínica de incapacidade anexa."
            elif cat_thoth == "3. EXAMES" or res_thoth.gatilhos_exame:
                cat_final = "3. EXAMES"
                motivo_arbitragem = "Thoth detectou formato de resultado de exame laboratorial."
            elif res_boitata.tipo_visual == "IDENTIFICACAO_PESSOAL":
                cat_final = "5. OUTROS"
                motivo_arbitragem = "Boitatá identificou layout de documento de identificação civil."
            else:
                cat_final = cat_boitata or "5. OUTROS"
                motivo_arbitragem = "Classificação determinada pela estrutura e layout visual."

        tipo_doc_final = self._deduzir_tipo_documento(cat_final, res_thoth, res_boitata)
        paciente_final = res_thoth.paciente_detectado or "[NÃO IDENTIFICADO]"
        emissor_final = res_thoth.emissor_detectado or "[NÃO IDENTIFICADO]"

        # Resumo Clínico e Alertas
        partes_resumo = []
        if res_thoth.cids:
            partes_resumo.append(f"CIDs: {', '.join(res_thoth.cids)}")
        if res_thoth.crms:
            partes_resumo.append(f"CRMs: {', '.join(res_thoth.crms)}")
        if res_boitata.descricao_visual:
            partes_resumo.append(res_boitata.descricao_visual)
        resumo_clinico = " | ".join(partes_resumo) if partes_resumo else "Documento catalogado pelo comitê de IA."

        alertas = res_boitata.alerta_qualidade or ""
        if not consenso_pleno:
            alertas = f"Divergência arbitrada: {motivo_arbitragem}. " + alertas

        dados = {
            "evidencias_visiveis": res_boitata.descricao_visual or res_thoth.texto_completo[:120],
            "categoria": cat_final,
            "tipo_documento": tipo_doc_final,
            "paciente": paciente_final,
            "emissor": emissor_final,
            "data": data_oficial,
            "status_legibilidade": status_leg,
            "motivo_legibilidade": motivo_leg,
            "rotacao_necessaria_graus": rotacao,
            "corte_ou_sombra": corte_sombra,
            "resumo_clinico": resumo_clinico,
            "alertas": alertas.strip(),
            "consenso_duplo": {
                "boitata_categoria": cat_boitata,
                "thoth_categoria": cat_thoth,
                "consenso": consenso_pleno,
                "arbitragem_motivo": motivo_arbitragem,
                "cids": res_thoth.cids,
                "crms": res_thoth.crms,
                "caracteres_ocr": res_thoth.tamanho_caracteres
            }
        }
        modelo_str = f"Boitatá ({res_boitata.tempo_execucao_s}s) + Thoth ({res_thoth.tempo_execucao_s}s) [{'Consenso' if consenso_pleno else 'Arbitrado'}]"
        return dados, modelo_str

    def auditar_documento(self, caminho_arquivo):
        """
        Executa a curadoria arquivística através do Comitê Dual Anti-Alucinação:
        1. Boitatá (🔥): Inspeção Visual, Orientação Espacial e Análise de Layout.
        2. Thoth (🪶): Escriba Rigoroso, OCR Google Cloud Vision e Datas Literais.
        3. Hermes (🏛️): Juiz de Arbitragem e Aplicação da Taxonomia Oficial da CSOAM.
        Fallback clássico via Gemini multimodal com temperatura 0.0 se necessário.
        """
        tipo = self.detectar_tipo_arquivo(caminho_arquivo)
        nome_simples = os.path.basename(caminho_arquivo)

        # ROTA PRINCIPAL: COMITÊ DUAL ANTI-ALUCINAÇÃO (BOITATÁ + THOTH)
        if tipo in ("imagem", "pdf"):
            try:
                with ThreadPoolExecutor(max_workers=2) as sub_exec:
                    f_boitata = sub_exec.submit(self.boitata.inspecionar_visual, caminho_arquivo)
                    f_thoth = sub_exec.submit(self.thoth.extrair_texto_arquivo, caminho_arquivo)
                    res_boitata = f_boitata.result()
                    res_thoth = f_thoth.result()

                return self._arbitrar_consenso(res_boitata, res_thoth, caminho_arquivo)
            except Exception as e_dual:
                print(f"⚠️ [Hermes] Erro no Comitê Dual Boitatá x Thoth: {e_dual}. Acionando fallback clássico...")

        # FALLBACK CLÁSSICO: GEMINI MULTIMODAL COM TEMPERATURA 0.0
        few_shot_memoria = self.memoria.obter_instrucoes_few_shot()

        prompt = f"""
Você é Hermes, o Arquivista Clínico e Biblioteconômico da CSOAM. Sua função é catalogar documentos médicos com rigor pericial absoluto.

{few_shot_memoria}

DIRETRIZES FUNDAMENTAIS CONTRA ALUCINAÇÕES (SIGA ESTRITAMENTE):
1. NUNCA ADIVINHE FATOS: Se um nome, data ou carimbo não estiver claramente visível no documento, use "[NÃO IDENTIFICADO]".
2. DATAS: Use o formato YYYY-MM-DD. Se apenas mês/ano for legível, use YYYY-MM-01. Se NENHUMA data for encontrada com certeza, use ESTRITAMENTE "9999-12-31".
3. EVIDÊNCIAS ANTES DA CLASSIFICAÇÃO: Primeiro transcreva as evidências encontradas no documento antes de emitir a categoria final.

TAXONOMIA OFICIAL CSOAM:
- "1. LAUDOS E RELATÓRIOS":
  * Todo e qualquer Laudo Médico, Relatório Médico, Atestado Médico, Parecer Médico, Sumário de Alta, Declaração de Saúde.
  * Relatórios de equipe multidisciplinar (psicologia, fisioterapia, fonoaudiologia, nutrição).
  * LAUDOS PERICIAIS MÉDICOS: Todo documento pericial com avaliação clínica e indicação de CID/incapacidade (incluindo Laudo SABI do INSS, Perícia Médica Previdenciária ou Perícia Médica Judicial).
  * REGRA CANÔNICA: Se contiver avaliação de saúde, diagnóstico, CID, prognóstico ou parecer de médico/perito sobre a saúde do paciente, É OBRIGATORIAMENTE "1. LAUDOS E RELATÓRIOS"! (EXCEÇÃO: Briefing Social e entrevistas sociais preenchidas pela secretaria da clínica são administrativos e devem ser classificados como "4. INSS").

- "2. RECEITAS MÉDICAS":
  * Receitas de medicamentos, receituário simples ou de controle especial, prescrições de tratamentos contínuos ou dietas.

- "3. EXAMES":
  * Resultados e laudos de exames complementares: sangue, urina, biópsia, raio-X, tomografia, ressonância, ultrassom, ecocardiograma, etc.

- "4. INSS":
  * Estritamente documentos ADMINISTRATIVOS e FINANCEIROS da previdência:
    Extrato CNIS, Carta de Concessão de Benefício, Memória de Cálculo de Benefício, Histórico de Créditos (HISCRE), Comunicação de Decisão sem laudo médico anexo, Comprovante de Agendamento, Briefing Social Previdenciário / Entrevista Social de Triagem.
  * ATENÇÃO ABSOLUTA: Se for laudo pericial médico emitido pelo perito do INSS contendo histórico clínico/CID (como o SABI), NÃO coloque em '4. INSS', classifique como '1. LAUDOS E RELATÓRIOS'!

- "5. OUTROS":
  * Documentos de identificação pessoal (RG, CPF, CNH, Certidões), Carteira de Trabalho, comprovantes de endereço, notas comerciais ou fotos avulsas.

CRITÉRIOS DE LEGIBILIDADE:
- "🟢 LEGÍVEL": Texto, diagnósticos ou imagens visíveis nítidas. Fotografias de pacientes, leitos hospitalares, procedimentos ou lesões são perfeitamente "🟢 LEGÍVEL" e pertencem a "5. OUTROS" ou "3. EXAMES". NUNCA marque uma fotografia clínica/hospitalar como ILEGÍVEL apenas por não conter texto!
- "🟡 PARCIALMENTE LEGÍVEL": Leitura possível com esforço, partes com iluminação fraca ou caligrafia difícil.
- "🔴 ILEGÍVEL": Texto médico essencial completamente borrado, carimbo/data/CRM cortados na margem, ou foto excessivamente escura que impede qualquer visualização.

ORIENTAÇÃO VISUAL OBRIGATÓRIA (DOCUMENTO SEMPRE EM PÉ):
O médico da CSOAM exige que TODO documento saia perfeitamente EM PÉ (vertical / orientação retrato) para leitura clínica.
Analise a orientação do texto, cabeçalhos, timbres e elementos anatômicos:
- Se o documento estiver deitado/virado de lado ou de cabeça para baixo, indique quantos graus no sentido HORÁRIO ele deve ser girado para ficar perfeitamente EM PÉ:
  * 0: O documento já está perfeitamente em pé (leitura normal de cima para baixo).
  * 90: O documento está deitado com o topo para a esquerda (precisa girar 90° no sentido horário).
  * 180: O documento está de ponta-cabeça (precisa girar 180°).
  * 270: O documento está deitado com o topo para a direita (precisa girar 270° no sentido horário / 90° anti-horário).

Retorne estritamente um JSON com a estrutura:
{{
  "evidencias_visiveis": "Descreva em 1 linha o que você realmente vê no documento",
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
}}
"""

        if tipo == "imagem":
            try:
                img = self.normalizar_imagem(caminho_arquivo)
                dados, modelo = self.chamar_ia_com_reflexao([img], prompt)
                return dados, modelo
            except Exception as e_img:
                return {
                    "evidencias_visiveis": "Falha na abertura da imagem",
                    "categoria": "5. OUTROS",
                    "tipo_documento": "Imagem com Erro de Leitura",
                    "paciente": "[ERRO]",
                    "emissor": "[ERRO]",
                    "data": "9999-12-31",
                    "status_legibilidade": "🔴 ILEGÍVEL",
                    "motivo_legibilidade": f"Erro técnico ao processar imagem: {str(e_img)}",
                    "rotacao_necessaria_graus": 0,
                    "corte_ou_sombra": True,
                    "resumo_clinico": "Falha na leitura da imagem",
                    "alertas": "Arquivo de imagem corrompido ou formato incompatível."
                }, "fallback"

        elif tipo == "pdf":
            try:
                tamanho_bytes = os.path.getsize(caminho_arquivo)
                # O limite de payload inline da API Gemini/Vertex AI é de ~20MB.
                # Para PDFs pesados (> 15MB) ou escaneados em alta resolução, extraímos
                # as páginas informativas iniciais (e a última) como imagens nítidas (DPI 150),
                # permitindo leitura perfeita de laudos, carimbos e datas sem estourar o limite de payload.
                if tamanho_bytes > 15 * 1024 * 1024:
                    import pymupdf
                    doc = pymupdf.open(caminho_arquivo)
                    total_p = len(doc)
                    indices = list(range(min(4, total_p)))
                    if total_p > 4 and (total_p - 1) not in indices:
                        indices.append(total_p - 1)

                    partes_conteudo = []
                    for idx_p in indices:
                        pix = doc[idx_p].get_pixmap(dpi=150)
                        img_bytes = pix.tobytes("jpeg")
                        partes_conteudo.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
                    doc.close()

                    dados, modelo = self.chamar_ia_com_reflexao(partes_conteudo, prompt)
                    return dados, modelo
                else:
                    with open(caminho_arquivo, "rb") as f_pdf:
                        pdf_bytes = f_pdf.read()

                    parte_pdf = types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf")
                    dados, modelo = self.chamar_ia_com_reflexao([parte_pdf], prompt)
                    return dados, modelo
            except Exception as e_pdf:
                # Se falhar no envio do PDF completo (ex: payload 400 ou formatação), tenta fallback via páginas de imagem
                try:
                    import pymupdf
                    doc = pymupdf.open(caminho_arquivo)
                    total_p = len(doc)
                    indices = list(range(min(3, total_p)))
                    partes_conteudo = []
                    for idx_p in indices:
                        pix = doc[idx_p].get_pixmap(dpi=150)
                        img_bytes = pix.tobytes("jpeg")
                        partes_conteudo.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
                    doc.close()
                    if partes_conteudo:
                        dados, modelo = self.chamar_ia_com_reflexao(partes_conteudo, prompt)
                        return dados, modelo
                except Exception:
                    pass

                return {
                    "evidencias_visiveis": "Falha na leitura do PDF",
                    "categoria": "5. OUTROS",
                    "tipo_documento": "PDF Não Analisado",
                    "paciente": "[ERRO]",
                    "emissor": "[ERRO]",
                    "data": "9999-12-31",
                    "status_legibilidade": "🔴 ILEGÍVEL",
                    "motivo_legibilidade": f"Erro técnico ao ler PDF: {str(e_pdf)}",
                    "rotacao_necessaria_graus": 0,
                    "corte_ou_sombra": True,
                    "resumo_clinico": "Falha na leitura",
                    "alertas": "Erro de leitura"
                }, "fallback"
        else:
            return {
                "evidencias_visiveis": "Formato não reconhecido",
                "categoria": "5. OUTROS",
                "tipo_documento": f"Arquivo Não Reconhecido ({nome_simples})",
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

    def processar_dossie_paciente(self, pasta_origem, pasta_destino, limite_arquivos=None):
        """
        Executa a curadoria completa do dossiê com:
        - Inventário inicial
        - Deduplicação por hash MD5 (zero perda de dados)
        - Processamento concorrente ultra-rápido (~45s)
        - Consolidação dos 5 PDFs canônicos
        - Emissão do Relatório Biblioteconômico Hermes
        """
        inicio_total = time.time()
        print("=" * 75)
        print("🏛️ HERMES — ARQUIVISTA CLÍNICO E BIBLIOTECONÔMICO (CSOAM)")
        print(f"📂 Dossiê de Origem:  {pasta_origem}")
        print(f"📁 Pasta de Destino:  {pasta_destino}")
        print("=" * 75)

        # 1. Verifica se há correções manuais deixadas pela equipe
        self.memoria.verificar_arquivo_correcoes_paciente(pasta_origem)

        os.makedirs(pasta_destino, exist_ok=True)

        # 2. Scanner Recursivo de Arquivos
        arquivos = []
        for raiz, _, files in os.walk(pasta_origem):
            for f in files:
                if not f.startswith(".") and f != "CORRECOES_DO_PACIENTE.json":
                    relativo = os.path.relpath(os.path.join(raiz, f), pasta_origem)
                    arquivos.append(relativo)
        arquivos.sort()

        print(f"📦 Total de arquivos inventariados no dossiê: {len(arquivos)}")

        # 3. Deduplicação Exata (MD5 Hash)
        hashes_vistos = {}
        arquivos_unicos = []
        duplicatas_descartadas = []

        for arq in arquivos:
            caminho = os.path.join(pasta_origem, arq)
            hasher = hashlib.md5()
            with open(caminho, "rb") as f_hash:
                for chunk in iter(lambda: f_hash.read(65536), b""):
                    hasher.update(chunk)
            h = hasher.hexdigest()

            if h in hashes_vistos:
                duplicatas_descartadas.append((arq, hashes_vistos[h]))
            else:
                hashes_vistos[h] = arq
                arquivos_unicos.append((arq, h, caminho))

        print(f"🔍 Duplicatas exatas eliminadas da compilação: {len(duplicatas_descartadas)}")
        for d, original in duplicatas_descartadas:
            print(f"   ↳ ⚠️ '{d}' é cópia idêntica de '{original}' (Preservado no arquivo bruto)")

        if limite_arquivos and limite_arquivos > 0:
            print(f"⚡ MODO DE TESTE: Limitando aos primeiros {limite_arquivos} arquivos.")
            arquivos_unicos = arquivos_unicos[:limite_arquivos]

        total_a_auditar = len(arquivos_unicos)
        print(f"\n🚀 Iniciando Curadoria de {total_a_auditar} documentos únicos via Hermes Worker Pool ({self.max_workers} threads)...\n")

        # 4. Memória de Cache Local
        caminho_cache = os.path.join(pasta_destino, "historico_auditoria.json")
        cache_auditoria = {}
        if os.path.exists(caminho_cache):
            try:
                with open(caminho_cache, "r", encoding="utf-8") as f_c:
                    cache_auditoria = json.load(f_c)
            except Exception:
                pass

        pasta_pendencias = os.path.join(pasta_destino, "PENDENCIAS_PEDIR_AO_PACIENTE")
        if os.path.exists(pasta_pendencias):
            shutil.rmtree(pasta_pendencias, ignore_errors=True)

        resultados_auditoria = []
        documentos_por_categoria = {cat: [] for cat in CATEGORIAS_OFICIAIS}
        documentos_ilegiveis = []
        documentos_amarelos = []

        def auditar_item_individual(item_info):
            arq_rel, h_md5, cam_full = item_info
            if h_md5 in cache_auditoria:
                cached = cache_auditoria[h_md5]
                return arq_rel, cam_full, cached.get("dados", {}), "Memória Local", True

            inicio_item = time.time()
            dados_item, mod_item = self.auditar_documento(cam_full)
            dur_item = time.time() - inicio_item
            return arq_rel, cam_full, dados_item, f"{mod_item} ({dur_item:.1f}s)", False

        # 5. Execução Paralela / Concorrente
        itens_para_analisar = arquivos_unicos
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futuros = [executor.submit(auditar_item_individual, item) for item in itens_para_analisar]

            for idx, futuro in enumerate(as_completed(futuros), 1):
                arq_rel, cam_full, dados, modelo_info, era_cache = futuro.result()

                hasher = hashlib.md5()
                with open(cam_full, "rb") as f_h:
                    for chunk in iter(lambda: f_h.read(65536), b""):
                        hasher.update(chunk)
                h_md5 = hasher.hexdigest()

                if not era_cache and "fallback" not in str(modelo_info).lower() and dados.get("paciente") != "[ERRO]":
                    cache_auditoria[h_md5] = {
                        "arquivo_original": arq_rel,
                        "dados": dados,
                        "modelo": modelo_info,
                        "auditado_em": datetime.now().isoformat()
                    }

                cat = dados.get("categoria", "5. OUTROS")
                if cat not in CATEGORIAS_OFICIAIS:
                    cat = "5. OUTROS"

                data_doc = dados.get("data", "9999-12-31")
                status_leg = dados.get("status_legibilidade", "🟢 LEGÍVEL")
                tipo_doc = dados.get("tipo_documento", "Documento")
                rotacao = dados.get("rotacao_necessaria_graus", 0)

                print(f"[{idx}/{total_a_auditar}] 📄 {arq_rel}")
                consenso_duplo = dados.get("consenso_duplo")
                if consenso_duplo:
                    status_c = "✅ Consenso 100%" if consenso_duplo.get("consenso") else f"⚖️ Arbitrado: {consenso_duplo.get('arbitragem_motivo')}"
                    print(f"    ↳ 🔥 Boitatá (Visual): {consenso_duplo.get('boitata_categoria')} | 🪶 Thoth (OCR): {consenso_duplo.get('thoth_categoria')} ({consenso_duplo.get('caracteres_ocr', 0)} chars)")
                    print(f"    ↳ 🏛️ Hermes (Decisão): {cat} [{status_c}]")
                    print(f"    ↳ Tipo: {tipo_doc} | Data: {data_doc} | Legibilidade: {status_leg} | Rot: {rotacao}°")
                else:
                    print(f"    ↳ Modelo: {modelo_info} | Categoria: {cat}")
                    print(f"    ↳ Tipo: {tipo_doc} | Data: {data_doc} | Legibilidade: {status_leg} | Rot: {rotacao}°")

                item_res = {
                    "arquivo_original": arq_rel,
                    "caminho_completo": cam_full,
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
                resultados_auditoria.append(item_res)

                # Regra de Ouro da Atena: imagens/fotografias hospitalares ou de pacientes em OUTROS não são pendências
                if "🔴" in status_leg or "ILEG" in status_leg.upper():
                    if cat == "5. OUTROS" and any(k in tipo_doc.lower() for k in ["foto", "paciente", "imagem", "registro", "hospital"]):
                        status_leg = "🟢 LEGÍVEL"
                        item_res["status_legibilidade"] = "🟢 LEGÍVEL"
                        item_res["motivo_legibilidade"] = "Registro fotográfico hospitalar/clínico legível (incorporado em Outros)"
                        dados["status_legibilidade"] = "🟢 LEGÍVEL"
                        dados["motivo_legibilidade"] = "Registro fotográfico hospitalar/clínico legível (incorporado em Outros)"
                        documentos_por_categoria[cat].append(item_res)
                    else:
                        documentos_ilegiveis.append(item_res)
                        os.makedirs(pasta_pendencias, exist_ok=True)
                        shutil.copy2(cam_full, os.path.join(pasta_pendencias, os.path.basename(arq_rel)))
                        print(f"    🚫 [Hermes Alerta] Documento ilegível separado para 'PENDENCIAS_PEDIR_AO_PACIENTE/'")
                else:
                    if "🟡" in status_leg or "PARCIAL" in status_leg.upper():
                        documentos_amarelos.append(item_res)
                    documentos_por_categoria[cat].append(item_res)

        # Salva o cache consolidado
        try:
            with open(caminho_cache, "w", encoding="utf-8") as f_c:
                json.dump(cache_auditoria, f_c, ensure_ascii=False, indent=2)
        except Exception:
            pass

        # 6. Consolidação dos PDFs Canônicos (Máximo 5 PDFs)
        print("\n" + "=" * 75)
        print("🏛️ HERMES: COMPILANDO OS VOLUMES CANÔNICOS EM PDF...")
        print("=" * 75)

        pdfs_gerados = []
        for cat in CATEGORIAS_OFICIAIS:
            docs = documentos_por_categoria[cat]
            if not docs:
                continue

            docs_ordenados = sorted(docs, key=lambda x: x["data"])
            nome_pdf_final = f"{cat}.pdf"
            caminho_pdf_final = os.path.join(pasta_destino, nome_pdf_final)

            merger = pypdf.PdfWriter()
            print(f"\n📚 Volume '{nome_pdf_final}' ({len(docs_ordenados)} documentos catalogados):")

            for d in docs_ordenados:
                print(f"   + [{d['data']}] {d['arquivo_original']} — {d['tipo_documento']}")
                try:
                    pdf_bytes = self.converter_para_pdf_bytes(d["caminho_completo"], d.get("rotacao_graus", 0))
                    leitor = pypdf.PdfReader(io.BytesIO(pdf_bytes))
                    for pagina in leitor.pages:
                        merger.add_page(pagina)
                except Exception as e_c:
                    print(f"   ⚠️ [Hermes] Erro ao incorporar '{d['arquivo_original']}': {e_c}")

            with open(caminho_pdf_final, "wb") as f_out:
                merger.write(f_out)

            tam_mb = os.path.getsize(caminho_pdf_final) / (1024 * 1024)
            print(f"   ✅ Volume compilado: {nome_pdf_final} ({tam_mb:.2f} MB)")
            pdfs_gerados.append(nome_pdf_final)

        # 7. Geração do Relatório Biblioteconômico Hermes
        print("\n📜 Hermes está lavrando o Relatório de Curadoria e Auditoria Clínica...")
        caminho_relatorio = os.path.join(pasta_destino, "RELATORIO_AUDITORIA_HUMANA.pdf")
        self.gerar_relatorio_hermes(
            caminho_pdf=caminho_relatorio,
            nome_paciente=os.path.basename(os.path.dirname(os.path.normpath(pasta_destino))) if os.path.basename(os.path.normpath(pasta_destino)) == 'saida' else os.path.basename(os.path.normpath(pasta_destino)),
            resultados=resultados_auditoria,
            ilegiveis=documentos_ilegiveis,
            amarelos=documentos_amarelos,
            duplicatas=duplicatas_descartadas,
            pdfs_gerados=pdfs_gerados
        )

        tempo_total = time.time() - inicio_total
        print("=" * 75)
        print(f"✨ DOSSIÊ FINALIZADO POR HERMES EM {tempo_total:.1f} SEGUNDOS COM SUCESSO TOTAL!")
        print("=" * 75)

        return {
            "resultados": resultados_auditoria,
            "ilegiveis": documentos_ilegiveis,
            "amarelos": documentos_amarelos,
            "duplicatas": duplicatas_descartadas,
            "pdfs_gerados": pdfs_gerados,
            "tempo_total": tempo_total
        }

    def gerar_relatorio_hermes(self, caminho_pdf, nome_paciente, resultados, ilegiveis, amarelos, duplicatas, pdfs_gerados):
        """Gera o laudo biblioteconômico oficial de auditoria com ReportLab."""
        doc = SimpleDocTemplate(
            caminho_pdf,
            pagesize=A4,
            leftMargin=28,
            rightMargin=28,
            topMargin=30,
            bottomMargin=30
        )
        styles = getSampleStyleSheet()

        cor_primaria = colors.HexColor('#002B49')
        cor_destaque = colors.HexColor('#006699')
        cor_erro = colors.HexColor('#D93025')
        cor_alerta = colors.HexColor('#F29900')
        cor_sucesso = colors.HexColor('#1E8E3E')

        style_titulo = ParagraphStyle('H_Titulo', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=cor_primaria)
        style_subtitulo = ParagraphStyle('H_Sub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, leading=14, textColor=cor_destaque)
        style_normal = ParagraphStyle('H_Norm', parent=styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=colors.HexColor('#333333'))
        style_header = ParagraphStyle('H_Head', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white)

        elementos = []
        elementos.append(Paragraph("CLÍNICA CSOAM — CURADORIA DOCUMENTAL MÉDICA", style_subtitulo))
        elementos.append(Paragraph("Relatório de Auditoria e Catalogação Biblioteconômica", style_titulo))
        elementos.append(Paragraph(f"Agente Responsável: <b>Hermes (Arquivista de IA)</b> | Dossiê: <b>{nome_paciente}</b> | Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", style_normal))
        elementos.append(Spacer(1, 10))
        elementos.append(HRFlowable(width="100%", thickness=1.5, color=cor_primaria, spaceAfter=12))

        # Sumário Executivo
        total = len(resultados)
        aprovados = total - len(ilegiveis)
        texto_sumario = f"""
        <b>Total de Documentos Analisados:</b> {total} | 
        <b>Aprovados nos Volumes:</b> {aprovados} | 
        <b>Pendências (Ilegíveis):</b> {len(ilegiveis)} | 
        <b>Volumes Canônicos Compilados:</b> {len(pdfs_gerados)} | 
        <b>Cópias Repetidas Eliminadas:</b> {len(duplicatas)}
        """
        elementos.append(Paragraph(texto_sumario, style_normal))
        elementos.append(Spacer(1, 12))

        # Tabela de Pendências se houver
        if ilegiveis:
            elementos.append(Paragraph("⚠️ DOCUMENTOS COM PENDÊNCIAS (SEPARADOS PARA NOVA FOTO)", style_subtitulo))
            dados_ileg = [[Paragraph("Arquivo Original", style_header), Paragraph("Motivo da Pendência", style_header)]]
            for il in ilegiveis:
                dados_ileg.append([
                    Paragraph(il["arquivo_original"], style_normal),
                    Paragraph(il.get("motivo_legibilidade") or "Qualidade insuficiente", style_normal)
                ])
            t_ileg = Table(dados_ileg, colWidths=[200, 335])
            t_ileg.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), cor_erro),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FFF5F5'), colors.white])
            ]))
            elementos.append(t_ileg)
            elementos.append(Spacer(1, 14))

        # Tabela Geral de Catalogação
        elementos.append(Paragraph("📋 INVENTÁRIO GERAL CATALOGADO POR HERMES", style_subtitulo))
        dados_geral = [[
            Paragraph("Volume Canônico", style_header),
            Paragraph("Data Doc.", style_header),
            Paragraph("Arquivo", style_header),
            Paragraph("Tipo Documental", style_header),
            Paragraph("Legibilidade", style_header)
        ]]

        for r in sorted(resultados, key=lambda x: (x["categoria"], x["data"])):
            dados_geral.append([
                Paragraph(r["categoria"], style_normal),
                Paragraph(r["data"], style_normal),
                Paragraph(r["arquivo_original"][:28], style_normal),
                Paragraph(r["tipo_documento"][:30], style_normal),
                Paragraph(r["status_legibilidade"], style_normal)
            ])

        t_geral = Table(dados_geral, colWidths=[120, 55, 130, 150, 80])
        t_geral.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), cor_primaria),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F8F9FA'), colors.white])
        ]))
        elementos.append(t_geral)

        try:
            doc.build(elementos)
        except Exception as e_rel:
            print(f"⚠️ [Hermes] Erro ao construir PDF do relatório: {e_rel}")
