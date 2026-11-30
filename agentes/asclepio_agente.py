#!/usr/bin/env python3
"""
⚕️ ASCLÉPIO — CRONISTA CLÍNICO E PERICIAL (CSOAM)
Agente Médico-Assistente de Inteligência Artificial para:
- Consolidação da Linha do Tempo Clínica e Diagnóstica (CIDs)
- Análise Previdenciária e Ocupacional (CNIS e Qualidade de Segurado)
- Detecção de Inconsistências e Divergências Documentais
- Extração de Evidências Visuais (Prints/Recortes de Carimbos e Conclusões)
- Emissão da Ficha Pericial Sintética para o Médico da Clínica
"""

import os
import sys
import json
import io
import time
from typing import Optional, List, Dict, Any
from datetime import datetime
from PIL import Image, ImageOps
import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Image as RLImage, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from pydantic import BaseModel, Field
from google.genai import types

from hermes_agente import inicializar_cliente_genai, MODELOS_PREFERENCIAIS
from asclepio_memoria import AsclepioMemoria
from temis_agente import ParecerTemisPrevidenciario, TemisJuridica


# ---------------------------------------------------------
# Estruturas de Dados Pydantic para Saída 100% Tipada e Rígida
# ---------------------------------------------------------

class ItemLinhaTempo(BaseModel):
    data: str = Field(description="Data do documento ou evento em YYYY-MM-DD")
    tipo_doc: str = Field(description="Ex: Laudo Ortopédico, RM Coluna, Perícia INSS SABI, Receituário")
    emissor_crm: str = Field(description="Médico ou instituição e CRM se visível (ex: Dr. Carlos - CRM/SP 123456)")
    diagnostico_cid: str = Field(description="CID e descrição da patologia (ex: M54.5 - Lombalgia crônica)")
    conclusao_incapacidade: str = Field(description="Conclusão médica (ex: Incapacidade laboral temporária, apto com restrição)")
    relevancia: str = Field(description="Por que é relevante para o médico da clínica")


class AnaliseCNIS(BaseModel):
    tem_cnis: bool = Field(description="Se foi localizado documento de CNIS ou histórico previdenciário")
    ultima_competencia_contribuicao: str = Field(description="Mês/Ano ou data da última contribuição/recolhimento identificado")
    ultimo_empregador_funcao: str = Field(description="Último vínculo ou função exercida (ex: Auxiliar de Limpeza - Empresa X)")
    tipo_segurado: str = Field(description="CLT / Empregado, Contribuinte Individual, Facultativo, etc.")
    status_qualidade_segurado: str = Field(description="Avaliação: Mantém qualidade de segurado (Período de graça até ...), Perda de qualidade, ou Em gozo de benefício")
    historico_vinculos_resumo: str = Field(description="Resumo sucinto dos vínculos de trabalho ao longo da vida contributiva")


class InconsistenciaPericial(BaseModel):
    nivel_alerta: str = Field(description="'CRITICO' ou 'ATENCAO'")
    titulo: str = Field(description="Título curto da divergência")
    descricao: str = Field(description="Explicação da divergência (ex: Laudo afirma incapacidade total, mas exame não apresenta compressão radicular)")
    pergunta_sugerida: str = Field(description="Pergunta chave sugerida para o médico fazer ao periciado durante a consulta")


class EvidenciaVisualDestaque(BaseModel):
    arquivo_origem: str = Field(description="Nome exato do arquivo original (ex: IMG-20260304-WA0144.jpeg ou laudo.pdf)")
    pagina: int = Field(default=1, description="Número da página (1-indexado) caso seja PDF")
    posicao_vertical: str = Field(description="'topo' (cabeçalho/paciente), 'meio' (corpo/CID), 'rodape' (carimbo/assinatura/CRM) ou 'documento_inteiro'")
    motivo_destaque: str = Field(description="Ex: Carimbo com CRM e CID do laudo mais recente")
    trecho_citado: str = Field(description="Texto exato transcrito do recorte")


class FichaPericialData(BaseModel):
    paciente_nome: str = Field(description="Nome completo do paciente")
    idade_ou_nascimento: str = Field(description="Idade ou data de nascimento")
    profissao_declarada: str = Field(description="Profissão habitual ou última exercida")
    resumo_executivo: str = Field(description="Síntese clínica pericial de 3 a 5 linhas contextualizando o caso")
    analise_cnis: AnaliseCNIS
    linha_do_tempo: list[ItemLinhaTempo] = Field(description="Eventos clínicos em ordem cronológica (máximo 8 mais relevantes)")
    inconsistencias: list[InconsistenciaPericial] = Field(description="Lista de contradições, lacunas temporais ou divergências")
    evidencias_visuais: list[EvidenciaVisualDestaque] = Field(description="Até 2 documentos para recorte de evidência visual com carimbo/assinatura")
    parecer_temis: Optional[ParecerTemisPrevidenciario] = Field(default=None, description="Parecer médico-legal e estratégia previdenciária elaborado pela Têmis")


# ---------------------------------------------------------
# Classe do Canvas Numerado e Rodapé ReportLab
# ---------------------------------------------------------

class FichaPericialCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_paginas = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_footer(num_paginas)
            super().showPage()
        super().save()

    def draw_footer(self, total_paginas):
        self.saveState()
        self.setFont('Helvetica', 7.5)
        self.setFillColor(colors.HexColor('#555555'))
        self.setStrokeColor(colors.HexColor('#cccccc'))
        self.setLineWidth(0.5)
        self.line(28, 26, 595.27 - 28, 26)
        
        texto_esq = "CSOAM | Ficha Pericial Sintética — Subsídio de Apoio Técnico ao Médico Perito"
        self.drawString(28, 16, texto_esq)
        self.drawRightString(595.27 - 28, 16, f"Página {self._pageNumber} de {total_paginas}")
        self.restoreState()


# ---------------------------------------------------------
# Agente Asclépio
# ---------------------------------------------------------

class AsclepioPericial:
    """Agente Médico-Assistente de Inteligência Artificial para Perícias da CSOAM."""

    def __init__(self):
        self.client = inicializar_cliente_genai()
        self.memoria = AsclepioMemoria()

    def extrair_textos_chaves_dossie(self, pasta_entrada):
        """
        Extrai texto digital nativo dos PDFs de entrada (especialmente CNIS, Briefing Social e Laudos digitais)
        para enriquecer a análise do Asclépio sem depender unicamente de OCR.
        """
        textos_chaves = {}
        for raiz, _, files in os.walk(pasta_entrada):
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext == ".pdf":
                    caminho = os.path.join(raiz, f)
                    try:
                        doc = pymupdf.open(caminho)
                        # Se for CNIS ou arquivo longo, lê as primeiras 6 páginas (onde estão cadastro e relações)
                        limite_paginas = min(6, len(doc))
                        txt_total = ""
                        for idx_p in range(limite_paginas):
                            txt_total += f"\n--- [{f} - PÁGINA {idx_p+1}] ---\n" + doc[idx_p].get_text()
                        
                        if len(txt_total.strip()) > 60:
                            textos_chaves[f] = txt_total[:12000]
                        doc.close()
                    except Exception as e_pdf:
                        print(f"⚠️ [Asclépio] Aviso ao ler texto de '{f}': {e_pdf}")
        return textos_chaves

    def recortar_snippet_imagem(self, caminho_arquivo, posicao_vertical, caminho_saida_png):
        """
        Gera um recorte visual de alta nitidez do documento para ilustrar a Ficha Pericial:
        - Suporta imagens (JPEG, PNG, etc) e PDFs (via PyMuPDF).
        - Posiciona o recorte de acordo com 'topo', 'meio', 'rodape' ou 'documento_inteiro'.
        """
        try:
            os.makedirs(os.path.dirname(caminho_saida_png), exist_ok=True)
            ext = os.path.splitext(caminho_arquivo)[1].lower()

            img_base = None

            if ext == ".pdf":
                doc = pymupdf.open(caminho_arquivo)
                if len(doc) > 0:
                    page = doc[0]
                    # Renderiza a 150 DPI para recorte legível sem ficar gigantesco
                    pix = page.get_pixmap(dpi=150)
                    img_base = Image.open(io.BytesIO(pix.tobytes("png")))
                doc.close()
            else:
                img_base = Image.open(caminho_arquivo)
                img_base = ImageOps.exif_transpose(img_base)

            if not img_base:
                return False

            if img_base.mode in ("RGBA", "P", "CMYK"):
                img_base = img_base.convert("RGB")

            w, h = img_base.size

            # Delimita o corte conforme a região indicada pelo Asclépio
            if posicao_vertical == "topo":
                box = (0, 0, w, int(h * 0.38))
            elif posicao_vertical == "rodape":
                box = (0, int(h * 0.58), w, h)
            elif posicao_vertical == "meio":
                box = (0, int(h * 0.28), w, int(h * 0.72))
            else:
                box = (0, 0, w, h)

            recorte = img_base.crop(box)

            # Redimensiona mantendo proporção com largura máxima de 900px
            if recorte.width > 900:
                fator = 900 / float(recorte.width)
                novo_h = int(recorte.height * fator)
                recorte = recorte.resize((900, novo_h), Image.Resampling.LANCZOS)

            recorte.save(caminho_saida_png, format="PNG", quality=90)
            return True
        except Exception as e:
            print(f"⚠️ [Asclépio] Falha ao gerar recorte de '{os.path.basename(caminho_arquivo)}': {e}")
            return False

    def analisar_dossie_clinico(self, pasta_entrada, dados_auditoria_hermes):
        """
        Executa a análise pericial completa consumindo o histórico estruturado do Hermes
        e gerando um objeto tipado FichaPericialData via Gemini.
        """
        if not self.client:
            raise RuntimeError("Cliente GenAI não inicializado no Asclépio.")

        # 1. Prepara o inventário consolidado do Hermes
        resumo_documentos = []
        for h, info in dados_auditoria_hermes.items():
            d = info.get("dados", {})
            resumo_documentos.append({
                "arquivo": info.get("arquivo_original", ""),
                "categoria": d.get("categoria", ""),
                "tipo": d.get("tipo_documento", ""),
                "data": d.get("data", ""),
                "emissor": d.get("emissor", ""),
                "resumo_clinico": d.get("resumo_clinico", ""),
                "alertas": d.get("alertas", "")
            })

        resumo_documentos.sort(key=lambda x: x.get("data", "9999-12-31"))

        # 2. Extrai texto bruto direto dos documentos digitais (CNIS, Briefing, etc)
        textos_digitais = self.extrair_textos_chaves_dossie(pasta_entrada)

        prompt_sistema = """
Você é Asclépio, o Perito Médico Assistente de IA da CSOAM (Clínica de Saúde Ocupacional e Assistência Médica).
Sua missão é atuar como o braço direito do Médico Perito da clínica, condensando os dados do paciente com rigor pericial absoluto.

DIRETRIZES DA ANÁLISE:
1. PAPEL DE ASSISTENTE: O médico da clínica é quem toma a decisão final. Você organiza, resume, aponta inconsistências e apresenta evidências visuais.
2. DADOS CADASTRAIS E CNIS:
   - Extraia o nome completo, idade ou data de nascimento e profissão habitual com base no CNIS e/ou Briefing Social.
   - Identifique a data do último vínculo/recolhimento e se há benefício previdenciário recente (ex: B31 - Auxílio-Doença).
   - Avalie a manutenção da Qualidade de Segurado (período de graça legal do art. 15 da Lei 8.213/91).
   - Resuma o perfil de trabalho (ex: empregado CLT, autônomo, facultativo).
3. LINHA DO TEMPO CLÍNICA:
   - Rastreie cronologicamente os CIDs diagnosticados, exames relevantes, internações/cirurgias e relatórios periciais.
4. DETECÇÃO DE INCONSISTÊNCIAS E DIVERGÊNCIAS (RED FLAGS):
   - Exames de imagem/laboratoriais sem alterações significativas vs. laudos alegando incapacidade total.
   - Divergências entre médicos assistentes ou com o laudo pericial do INSS (SABI).
   - Ausência de laudos recentes (tempo > 6 ou 12 meses sem acompanhamento).
   - Medicamentos incompatíveis com a gravidade alegada.
   - Forneça uma pergunta estratégica para o médico da clínica fazer ao paciente durante o exame pericial presencial.
5. EVIDÊNCIAS VISUAIS (ATÉ 2 PRINTS):
   - Escolha até 2 arquivos de onde recortar um print importante (ex: o carimbo do laudo mais recente com CID, ou a conclusão de uma ressonância/relatório).
   - Indique se o trecho relevante está no 'topo', 'meio' ou 'rodape'.
"""

        instrucoes_memoria = self.memoria.obter_instrucoes_few_shot()

        conteudo_prompt = f"""
{prompt_sistema}

{instrucoes_memoria}

INVENTÁRIO DOS DOCUMENTOS DO PACIENTE (AUDITADOS PELO HERMES):
{json.dumps(resumo_documentos, ensure_ascii=False, indent=2)}

TEXTOS EXTRAÍDOS DE DOCUMENTOS DIGITAIS E CNIS (SE HOUVER):
{json.dumps(textos_digitais, ensure_ascii=False, indent=2)}

Analise os dados e retorne a Ficha Pericial rigorosamente conforme o esquema estruturado.
"""

        ultimo_erro = None
        for tentativa in range(1, 4):
            for modelo in MODELOS_PREFERENCIAIS:
                try:
                    res = self.client.models.generate_content(
                        model=modelo,
                        contents=[conteudo_prompt],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=FichaPericialData,
                            temperature=0.0
                        )
                    )
                    dados_json = json.loads(res.text)
                    ficha = FichaPericialData(**dados_json)

                    # ⚖️ Convocação da Têmis para traçar o Parecer Médico-Jurídico & Estratégia Previdenciária
                    try:
                        print("⚖️ [Têmis] Convocada para traçar o Parecer Médico-Jurídico & Estratégia Previdenciária...")
                        temis = TemisJuridica()
                        cids_l = [it.diagnostico_cid for it in ficha.linha_do_tempo if it.diagnostico_cid]
                        parecer_temis = temis.analisar_estrategia_previdenciaria(
                            paciente_nome=ficha.paciente_nome,
                            profissao=ficha.profissao_declarada,
                            resumo_clinico=ficha.resumo_executivo,
                            analise_cnis_dict=ficha.analise_cnis.model_dump(),
                            cids_identificados=cids_l
                        )
                        ficha.parecer_temis = parecer_temis
                        print(f"✅ [Têmis] Parecer concluído com sucesso: Benefício Sugerido -> '{parecer_temis.beneficio_sugerido}'")
                    except Exception as e_temis:
                        print(f"⚠️ [Asclépio] Aviso: falha não impeditiva na análise da Têmis: {e_temis}")

                    return ficha, modelo
                except Exception as e:
                    ultimo_erro = e
                    time.sleep(1.5 * tentativa)
                    continue

        raise RuntimeError(f"Asclépio não conseguiu processar a perícia após múltiplas tentativas: {ultimo_erro}")

    def gerar_pdf_ficha_pericial(self, dados_ficha: FichaPericialData, pasta_saida, pasta_entrada):
        """
        Gera a '0. FICHA_PERICIAL_SINTETICA.pdf' usando ReportLab:
        - Layout executivo de 1 a 2 páginas A4 de alta densidade.
        - Recortes visuais incorporados.
        - Tabela de CNIS, Linha do Tempo e Inconsistências.
        """
        caminho_pdf_final = os.path.join(pasta_saida, "0. FICHA_PERICIAL_SINTETICA.pdf")
        pasta_recortes = os.path.join(pasta_saida, "_recortes_asclepio")
        os.makedirs(pasta_recortes, exist_ok=True)

        doc = SimpleDocTemplate(
            caminho_pdf_final,
            pagesize=A4,
            leftMargin=26,
            rightMargin=26,
            topMargin=26,
            bottomMargin=32
        )

        styles = getSampleStyleSheet()

        cor_primaria = colors.HexColor('#002B49')      # Azul escuro institucional
        cor_secundaria = colors.HexColor('#006699')    # Azul médico
        cor_alerta = colors.HexColor('#B71C1C')        # Vermelho pericial
        cor_fundo_cinza = colors.HexColor('#F4F6F8')
        cor_fundo_alerta = colors.HexColor('#FFF3F3')

        st_cabecalho_inst = ParagraphStyle('A_Inst', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, leading=12, textColor=cor_secundaria)
        st_titulo = ParagraphStyle('A_Tit', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=14, leading=17, textColor=cor_primaria)
        st_subtitulo = ParagraphStyle('A_Sub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=cor_primaria)
        st_texto = ParagraphStyle('A_Txt', parent=styles['Normal'], fontName='Helvetica', fontSize=7.8, leading=10.5, textColor=colors.HexColor('#222222'))
        st_texto_bold = ParagraphStyle('A_TxtB', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.8, leading=10.5, textColor=colors.HexColor('#111111'))
        st_header_tabela = ParagraphStyle('A_HTab', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.white)
        st_cell_tabela = ParagraphStyle('A_CTab', parent=styles['Normal'], fontName='Helvetica', fontSize=7.2, leading=9.2, textColor=colors.HexColor('#222222'))
        st_alerta_tit = ParagraphStyle('A_AltT', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=cor_alerta)
        st_alerta_txt = ParagraphStyle('A_AltTxt', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=colors.HexColor('#333333'))

        elementos = []

        # 1. Banner Superior
        tabela_topo = Table([
            [
                Paragraph("<b>CLÍNICA CSOAM — SAÚDE OCUPACIONAL & ASSISTÊNCIA MÉDICA</b><br/><font color='#006699'>Inteligência Integrada: <b>Asclépio (Medicina) & Têmis (Direito Previdenciário)</b></font>", st_cabecalho_inst),
                Paragraph(f"<b>Data da Emissão:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}<br/><font color='#555555'>Documento de Uso Médico Interno</font>", ParagraphStyle('A_TopoDir', parent=st_texto, alignment=2))
            ]
        ], colWidths=[360, 183])
        tabela_topo.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2),
            ('TOPPADDING', (0,0), (-1,-1), 0),
        ]))
        elementos.append(tabela_topo)
        elementos.append(Spacer(1, 4))
        elementos.append(Paragraph("FICHA CLÍNICO-PERICIAL SINTÉTICA (SUMÁRIO PRÉ-PERÍCIA)", st_titulo))
        elementos.append(Spacer(1, 4))
        elementos.append(HRFlowable(width="100%", thickness=1.5, color=cor_primaria, spaceAfter=8))

        # 2. Card de Identificação e Resumo Executivo
        cnis = dados_ficha.analise_cnis
        dados_paciente_grid = [
            [
                Paragraph(f"<b>Paciente:</b> {dados_ficha.paciente_nome.upper()}", st_texto_bold),
                Paragraph(f"<b>Idade / Nascimento:</b> {dados_ficha.idade_ou_nascimento}", st_texto),
                Paragraph(f"<b>Profissão Declarada:</b> {dados_ficha.profissao_declarada}", st_texto)
            ],
            [
                Paragraph(f"<b>Última Contribuição (CNIS):</b> {cnis.ultima_competencia_contribuicao}", st_texto_bold),
                Paragraph(f"<b>Último Vínculo / Empregador:</b> {cnis.ultimo_empregador_funcao}", st_texto),
                Paragraph(f"<b>Status Segurado:</b> <font color='#006699'><b>{cnis.status_qualidade_segurado}</b></font>", st_texto_bold)
            ]
        ]
        t_paciente = Table(dados_paciente_grid, colWidths=[200, 175, 168])
        t_paciente.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), cor_fundo_cinza),
            ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor('#D0D7DE')),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 6),
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
        ]))
        elementos.append(t_paciente)
        elementos.append(Spacer(1, 6))

        # Resumo Executivo
        texto_resumo = f"<b>SÍNTESE EXECUTIVA DO CASO:</b> {dados_ficha.resumo_executivo}"
        t_resumo = Table([[Paragraph(texto_resumo, st_texto)]], colWidths=[543])
        t_resumo.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EBF3F8')),
            ('BOX', (0,0), (-1,-1), 0.8, cor_secundaria),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        elementos.append(t_resumo)
        elementos.append(Spacer(1, 8))

        # 3. Linha do Tempo Clínica e Diagnóstica
        elementos.append(Paragraph("LINHA DO TEMPO CLÍNICA & EVOLUÇÃO DIAGNÓSTICA", st_subtitulo))
        elementos.append(Spacer(1, 3))

        dados_lt = [[
            Paragraph("Data", st_header_tabela),
            Paragraph("Documento", st_header_tabela),
            Paragraph("Médico / Instituição / CRM", st_header_tabela),
            Paragraph("Diagnóstico / CID", st_header_tabela),
            Paragraph("Conclusão / Incapacidade", st_header_tabela)
        ]]

        for it in dados_ficha.linha_do_tempo:
            dados_lt.append([
                Paragraph(it.data, st_cell_tabela),
                Paragraph(it.tipo_doc[:26], st_cell_tabela),
                Paragraph(it.emissor_crm[:28], st_cell_tabela),
                Paragraph(f"<b>{it.diagnostico_cid}</b>", st_cell_tabela),
                Paragraph(it.conclusao_incapacidade, st_cell_tabela)
            ])

        t_lt = Table(dados_lt, colWidths=[55, 105, 115, 130, 138])
        t_lt.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), cor_primaria),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D0D7DE')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
            ('LEFTPADDING', (0,0), (-1,-1), 4),
            ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ]))
        elementos.append(t_lt)
        elementos.append(Spacer(1, 10))

        # 4. Inconsistências & Alertas Periciais (Red Flags)
        if dados_ficha.inconsistencias:
            elementos.append(Paragraph("PONTOS DE ATENÇÃO & POSSÍVEIS DIVERGÊNCIAS PERICIAIS", st_subtitulo))
            elementos.append(Spacer(1, 3))

            dados_incons = []
            for inc in dados_ficha.inconsistencias:
                bloco_inc = [
                    Paragraph(f"<b>[{inc.nivel_alerta.upper()}] {inc.titulo}</b>", st_alerta_tit),
                    Paragraph(f"{inc.descricao}", st_alerta_txt),
                    Paragraph(f"💡 <i>Pergunta sugerida para a perícia:</i> <b>{inc.pergunta_sugerida}</b>", st_texto_bold)
                ]
                dados_incons.append([bloco_inc])

            t_incons = Table(dados_incons, colWidths=[543])
            t_incons.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), cor_fundo_alerta),
                ('BOX', (0,0), (-1,-1), 1, cor_alerta),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#F0B2B2')),
                ('TOPPADDING', (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ('LEFTPADDING', (0,0), (-1,-1), 7),
                ('RIGHTPADDING', (0,0), (-1,-1), 7),
            ]))
            elementos.append(t_incons)
            elementos.append(Spacer(1, 8))

        # 5. Parecer Médico-Jurídico & Estratégia Previdenciária (Têmis)
        if hasattr(dados_ficha, 'parecer_temis') and dados_ficha.parecer_temis:
            pt = dados_ficha.parecer_temis
            elementos.append(Paragraph("⚖️ ESTRATÉGIA PREVIDENCIÁRIA & FUNDAMENTAÇÃO LEGAL (TÊMIS)", st_subtitulo))
            elementos.append(Spacer(1, 3))

            cor_borda_temis = colors.HexColor('#002B49')
            cor_fundo_temis_box = colors.HexColor('#F8FAFC')
            st_temis_ben = ParagraphStyle('T_Ben', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.HexColor('#004085'))
            st_temis_tese = ParagraphStyle('T_Tese', parent=styles['Normal'], fontName='Helvetica', fontSize=7.3, leading=9.6, textColor=colors.HexColor('#1A202C'))
            st_temis_legal = ParagraphStyle('T_Legal', parent=styles['Normal'], fontName='Helvetica', fontSize=7.0, leading=8.8, textColor=colors.HexColor('#2D3748'))
            st_temis_alerta = ParagraphStyle('T_Alt', parent=styles['Normal'], fontName='Helvetica', fontSize=7.0, leading=8.8, textColor=colors.HexColor('#721C24'))

            itens_leis = "<br/>".join([f"• {lei}" for lei in pt.fundamentacao_legal[:4]])
            itens_armadilhas = "<br/>".join([f"• {arm}" for arm in pt.armadilhas_do_inss[:3]])
            itens_check = ", ".join(pt.checklist_documental_obrigatorio[:4])

            bloco_temis = [
                [
                    Paragraph(f"<b>BENEFÍCIO SUGERIDO:</b> <font color='#004085'><b>{pt.beneficio_sugerido}</b></font>", st_temis_ben)
                ],
                [
                    Paragraph(f"<b>FUNDAMENTAÇÃO LEGAL OFICIAL:</b><br/>{itens_leis}", st_temis_legal)
                ],
                [
                    Paragraph(f"<b>A 'JOGADA DE INFORMAÇÃO' (TESE MÉDICO-LEGAL PARA O LAUDO):</b><br/>{pt.tese_medico_juridica}", st_temis_tese)
                ],
                [
                    Paragraph(f"<b>ARMADILHAS DO INSS (ONDE O PERITO VAI TENTAR NEGAR):</b><br/>{itens_armadilhas}", st_temis_alerta)
                ],
                [
                    Paragraph(f"<b>CHECKLIST DE PROVAS PARA O PACIENTE (LEVAR AO INSS):</b> <i>{itens_check}</i>", st_temis_legal)
                ]
            ]
            t_temis = Table(bloco_temis, colWidths=[543])
            t_temis.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), cor_fundo_temis_box),
                ('BOX', (0,0), (-1,-1), 1, cor_borda_temis),
                ('LINEBELOW', (0,0), (-1,0), 0.5, colors.HexColor('#D0D7DE')),
                ('LINEBELOW', (0,1), (-1,1), 0.5, colors.HexColor('#D0D7DE')),
                ('LINEBELOW', (0,2), (-1,2), 0.5, colors.HexColor('#D0D7DE')),
                ('LINEBELOW', (0,3), (-1,3), 0.5, colors.HexColor('#D0D7DE')),
                ('TOPPADDING', (0,0), (-1,-1), 3),
                ('BOTTOMPADDING', (0,0), (-1,-1), 3),
                ('LEFTPADDING', (0,0), (-1,-1), 6),
                ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ]))
            elementos.append(t_temis)
            elementos.append(Spacer(1, 8))

        # 6. Evidências Visuais Recortadas (Prints de Carimbos e Conclusões)
        recortes_gerados = []
        if dados_ficha.evidencias_visuais:
            elementos.append(Paragraph("EVIDÊNCIAS VISUAIS CHAVE RECORTADAS DO DOSSIÊ (PRINTS)", st_subtitulo))
            elementos.append(Spacer(1, 3))

            for idx, ev in enumerate(dados_ficha.evidencias_visuais[:2], 1):
                caminho_arq = os.path.join(pasta_entrada, ev.arquivo_origem)
                if not os.path.exists(caminho_arq):
                    # Tenta localizar arquivo recursivamente em pasta_entrada
                    for r, _, fls in os.walk(pasta_entrada):
                        if ev.arquivo_origem in fls:
                            caminho_arq = os.path.join(r, ev.arquivo_origem)
                            break

                caminho_snippet_png = os.path.join(pasta_recortes, f"print_evidencia_{idx}.png")
                sucesso = False
                if os.path.exists(caminho_arq):
                    sucesso = self.recortar_snippet_imagem(caminho_arq, ev.posicao_vertical, caminho_snippet_png)

                if sucesso and os.path.exists(caminho_snippet_png):
                    recortes_gerados.append((ev, caminho_snippet_png))

            if recortes_gerados:
                col_w = 543 / len(recortes_gerados)
                linha_imgs = []
                linha_legendas = []

                for ev_info, img_path in recortes_gerados:
                    # Carrega a imagem ajustando proporção no box da célula
                    try:
                        with Image.open(img_path) as im_p:
                            w_i, h_i = im_p.size
                            largura_box = col_w - 14
                            altura_box = min(110, (h_i / w_i) * largura_box)
                            rl_img = RLImage(img_path, width=largura_box, height=altura_box)
                            linha_imgs.append(rl_img)
                    except Exception:
                        linha_imgs.append(Paragraph(f"<i>[Falha na imagem: {ev_info.arquivo_origem}]</i>", st_texto))

                    legenda = f"<b>{ev_info.motivo_destaque}</b><br/><font color='#555555'>{ev_info.arquivo_origem}</font><br/><i>\"{ev_info.trecho_citado[:90]}\"</i>"
                    linha_legendas.append(Paragraph(legenda, st_cell_tabela))

                tabela_recortes = [linha_imgs, linha_legendas]
                t_evid = Table(tabela_recortes, colWidths=[col_w] * len(recortes_gerados))
                t_evid.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,-1), colors.white),
                    ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor('#CCCCCC')),
                    ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E0E0E0')),
                    ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('TOPPADDING', (0,0), (-1,-1), 4),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                    ('LEFTPADDING', (0,0), (-1,-1), 5),
                    ('RIGHTPADDING', (0,0), (-1,-1), 5),
                ]))
                elementos.append(t_evid)
                elementos.append(Spacer(1, 10))

        # 6. Campo de Assinatura do Médico Perito e Disclaimer Legal
        bloco_assinatura = [
            [
                Paragraph("<b>PARECER / CONCLUSÃO DO MÉDICO PERITO DA CSOAM:</b><br/>"
                          "[ &nbsp; ] APTO &nbsp;&nbsp;&nbsp;&nbsp; "
                          "[ &nbsp; ] INCAPACIDADE TEMPORÁRIA &nbsp;&nbsp;&nbsp;&nbsp; "
                          "[ &nbsp; ] INCAPACIDADE PERMANENTE &nbsp;&nbsp;&nbsp;&nbsp; "
                          "[ &nbsp; ] NEXO OCUPACIONAL CONFIRMADO<br/><br/>"
                          "Assinatura / Carimbo do Médico: __________________________________________________", st_texto),
            ]
        ]
        t_ass = Table(bloco_assinatura, colWidths=[543])
        t_ass.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#FAFAFA')),
            ('BOX', (0,0), (-1,-1), 0.8, cor_primaria),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        elementos.append(t_ass)
        elementos.append(Spacer(1, 6))

        disclaimer = (
            "<i>Aviso Legal: Documento técnico produzido por Inteligência Artificial (Agente Asclépio) exclusivamente para "
            "apoio e subsídio à perícia clínica e ocupacional. As conclusões diagnósticas, prognósticas e de capacidade "
            "laborativa cabem com exclusividade ao Médico Perito Responsável da CSOAM.</i>"
        )
        elementos.append(Paragraph(disclaimer, ParagraphStyle('A_Disc', parent=st_texto, fontSize=6.5, leading=8.5, textColor=colors.HexColor('#777777'))))

        # Compila o PDF
        doc.build(elementos, canvasmaker=FichaPericialCanvas)
        tam_kb = os.path.getsize(caminho_pdf_final) / 1024
        print(f"✨ [Asclépio] '0. FICHA_PERICIAL_SINTETICA.pdf' compilada com sucesso ({tam_kb:.1f} KB)!")
        return caminho_pdf_final

    def processar_paciente(self, pasta_entrada, pasta_saida):
        """
        Ponto de entrada integrado:
        1. Lê o histórico de auditoria deixado pelo Hermes.
        2. Realiza a análise clínico-pericial via Gemini estruturado.
        3. Recorta as evidências visuais selecionadas.
        4. Compila a Ficha Pericial Sintética em PDF.
        """
        caminho_historico = os.path.join(pasta_saida, "historico_auditoria.json")
        if not os.path.exists(caminho_historico):
            print("⚠️ [Asclépio] Arquivo 'historico_auditoria.json' não encontrado para análise.")
            return None

        print("\n" + "=" * 75)
        print("⚕️ ASCLÉPIO — CRONISTA CLÍNICO E PERICIAL ASSUMINDO O DOSSIÊ...")
        print("=" * 75)

        with open(caminho_historico, "r", encoding="utf-8") as f_h:
            historico = json.load(f_h)

        inicio = time.time()
        print("🧠 [Asclépio] Analisando histórico, CNIS, linha do tempo e inconsistências...")
        dados_ficha, modelo_usado = self.analisar_dossie_clinico(pasta_entrada, historico)
        tempo_ia = time.time() - inicio
        print(f"✅ [Asclépio] Análise pericial concluída via {modelo_usado} em {tempo_ia:.1f}s!")

        caminho_pdf = self.gerar_pdf_ficha_pericial(dados_ficha, pasta_saida, pasta_entrada)
        return caminho_pdf, dados_ficha


class RespostaClinicaLive(BaseModel):
    doenca_identificada: str = Field(description="Patologia, CID ou condição médica citada pelo seguidor")
    orientacao_medico_pericial: str = Field(description="A orientação pericial direta para o Dr. Cleverson responder na live em 2 a 3 frases claras e objetivas")
    exames_laudos_chave: str = Field(description="Os exames complementares e documentos fundamentais que o perito do INSS/judicial exige para esse caso")
    armadilha_pericial: str = Field(description="O erro comum ou motivo principal pelo qual o INSS nega esse benefício")


def consultar_asclepio_para_live(duvida_paciente: str, contexto_doenca: str = "") -> Dict[str, Any]:
    """
    Sub-rotina médica ultrarrápida do Asclépio para suporte em tempo real durante transmissões ao vivo.
    Analisa a dúvida clínica/médico-pericial enviada pelo chat e formula a fundamentação para o Dr. Cleverson.
    """
    if not duvida_paciente or len(duvida_paciente.strip()) < 3:
        return {}

    client = inicializar_cliente_genai()
    if not client:
        return {}

    prompt_sistema = """
Você é o ASCLÉPIO (⚕️), o Cronista Clínico e Pericial da CSOAM (Saúde Ocupacional e Assistência Médica).
Você atua como o SUPORTE MÉDICO-PERICIAL DE BASTIDORES do Dr. Cleverson Redivo (@drcleversonredivo) durante uma live ao vivo.

Seu objetivo é analisar a dúvida de um seguidor/paciente que acabou de aparecer no chat da live e fornecer, em linguagem médica precisa e direta:
1. A doença / CID ou condição identificada.
2. A orientação médico-pericial chave para o Dr. Cleverson falar no microfone (2 a 3 frases afiadas, ensinando a provar incapacidade funcional e não apenas diagnóstico).
3. Quais exames de imagem, relatórios ou testes de mobilidade são indispensáveis levar na perícia.
4. A maior armadilha do INSS para esse caso (ex: alegar que é doença degenerativa, indeferir por falta de DII, ou avaliar só o raio-X).
Seja extremamente enxuto, clínico e assertivo.
"""
    prompt_usuario = f"""
DÚVIDA DO SEGUIDOR NO CHAT:
"{duvida_paciente}"

CONTEXTO ADICIONAL / TÓPICO DA LIVE:
{contexto_doenca}
"""
    for modelo in MODELOS_PREFERENCIAIS:
        try:
            res = client.models.generate_content(
                model=modelo,
                contents=[prompt_sistema, prompt_usuario],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=RespostaClinicaLive,
                    temperature=0.2
                )
            )
            return json.loads(res.text)
        except Exception:
            continue
    return {}


if __name__ == "__main__":
    if len(sys.argv) > 2:
        p_ent = sys.argv[1]
        p_sai = sys.argv[2]
        asclepio = AsclepioPericial()
        asclepio.processar_paciente(p_ent, p_sai)
    else:
        print("Uso: python asclepio_agente.py <pasta_entrada> <pasta_saida>")
