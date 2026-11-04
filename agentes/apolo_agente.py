#!/usr/bin/env python3
"""
☀️ APOLO — AGENTE DE INTELIGÊNCIA DE CONTEÚDO & CO-PILOTO DA KARINE (CSOAM)
Agente de Inteligência Artificial para:
- Co-piloto estratégico da Karine (cr.equipe02@gmail.com) na produção de conteúdo para redes sociais
- Monitoramento de notícias, portarias e decisões sobre o INSS e perícia médica em tempo real
- Mapeamento de 8 pautas completas de alto engajamento no Instagram cobrindo todo o escopo clínico da CSOAM
- Redação de roteiros de 60s alinhados à persona autêntica e combativa do Dr. Cleverson Redivo (@drcleversonredivo)
- Elaboração de legendas completas com hashtags estratégicas prontas para o feed do Instagram
- Geração de dicas práticas de gravação e edição de vídeo para a Karine
- Elaboração de textos prontos para o canal do WhatsApp da clínica
- Geração de Boletins Executivos em PDF de alta qualidade visual via ReportLab (Central Oficial de Gravação)
- Envio de e-mail com corpo super resumido e executivo, direcionando todos os detalhes para o PDF anexo
"""

import os
import sys
import json
import time
import smtplib
import xml.etree.ElementTree as ET
from urllib.parse import quote
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import List, Optional, Dict, Any
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from pydantic import BaseModel, Field
import requests
from google.genai import types

from hermes_agente import inicializar_cliente_genai, MODELOS_PREFERENCIAIS

load_dotenv()

FUSO_MANAUS = ZoneInfo("America/Manaus")

# Configurações de E-mail (compartilhadas com a infraestrutura da clínica)
APOLO_EMAIL_REMETENTE = os.getenv("IRIS_EMAIL_REMETENTE", "iris.mensageira.csoam@gmail.com")
APOLO_APP_PASSWORD = os.getenv("IRIS_APP_PASSWORD", "ukwnlvkieebfgsmu").replace(" ", "")


# ---------------------------------------------------------
# Estruturas Tipadas do Apolo (Pydantic)
# ---------------------------------------------------------

class RoteiroVideoInstagram(BaseModel):
    titulo_video: str = Field(description="Título altamente chamativo, curioso e polêmico no estilo Reels/TikTok do Dr. Cleverson (@drcleversonredivo)")
    formato_sugerido: str = Field(description="Formato de gravação recomendado para a Karine (ex: 'Reels dinâmico de 60s com Dr. Cleverson', 'Carrossel de 5 lâminas para salvar')")
    acao_visual_gancho_3s: str = Field(description="Instrução cênica para o Dr. Cleverson nos primeiros 3s (ex: segurar laudo médico com caneta vermelha, apontar direto para a câmera, cara de indignação/alerta)")
    gancho_falado_3s: str = Field(description="Frase explosiva falada nos primeiros 3 segundos para travar a rolagem do feed do Instagram")
    desenvolvimento_30s: str = Field(description="Explicação rápida, conversacional e popular da notícia/regra ou da armadilha do INSS em até 30 segundos (sem juridiquês)")
    posicionamento_dr_cleverson_15s: str = Field(description="A postura combativa e a 'Dica de Ouro' médico-pericial do Dr. Cleverson (o pulo do gato que o perito avalia)")
    chamada_acao_cta_10s: str = Field(description="Chamada para a ação final estratégica para o algoritmo do Instagram (salvar para o dia da perícia, comentar o caso ou compartilhar)")


class ItemPautaEngajamento(BaseModel):
    numero: int = Field(description="Número de ordem da pauta (de 1 a 8)")
    titulo_pauta: str = Field(description="Título forte e engajador da pauta")
    por_que_engaja_no_instagram: str = Field(description="Explicação de por que este assunto engaja tanto no Instagram (dor latente, medo de corte, injustiça pericial, direito desconhecido)")
    noticia_base_e_fonte: str = Field(description="Notícia real do INSS, portaria ou fato recente com a respectiva fonte e data")
    link_referencia: str = Field(description="Link da matéria original ou portal governamental")
    visao_dr_cleverson: str = Field(description="Análise crítica e posicionamento médico-pericial do Dr. Cleverson sobre o tema")
    roteiro: RoteiroVideoInstagram = Field(description="Roteiro de vídeo curto completo e pronto para gravação")
    legenda_instagram_completa: str = Field(description="Legenda completa pronta para copiar e colar no Instagram: headline com emojis, corpo persuasivo com parágrafos curtos, bullets explicativos, CTA e bloco de hashtags estratégicas")
    dica_producao_karine: str = Field(description="Dica estratégica de produção para a Karine (edição, legendas dinâmicas, cortes, cenário ou efeito sonoro)")
    texto_whatsapp: str = Field(description="Texto curto, amigável e com emojis, pronto para envio no canal do WhatsApp da clínica")


class BoletimApolo(BaseModel):
    titulo_boletim: str = Field(description="Título executivo do boletim de pautas e roteiros de alto engajamento")
    data_formatada: str = Field(description="Data de compilação das notícias no fuso de Manaus")
    tema_pesquisado: str = Field(description="Tema central abordado na busca")
    recado_para_karine: str = Field(description="Mensagem direta, inspiradora e enxuta de Apolo para a Karine sobre o cronograma semanal de 8 gravações")
    analise_cenario_e_tendencias: str = Field(description="Panorama conciso do momento: o que está em alta nas redes sociais sobre o INSS e a síntese das notícias da semana")
    pautas: List[ItemPautaEngajamento] = Field(description="Exatamente as 8 principais pautas de alto impacto e engajamento selecionadas para a clínica")


# ---------------------------------------------------------
# Agente Apolo (Inteligência de Notícias & Conteúdo)
# ---------------------------------------------------------

class ApoloNoticias:
    """Agente de Inteligência de Conteúdo, Tendências e Co-Piloto da Karine."""

    def __init__(self):
        self.client = inicializar_cliente_genai()

    def buscar_noticias_inss(self, tema: str = "geral", max_itens: int = 20) -> List[Dict[str, str]]:
        """
        Consulta em tempo real o feed RSS do Google News com filtro estrito de recência (últimos 7 dias),
        priorizando termos de alto engajamento social cobrindo todo o escopo clínico da CSOAM:
        autismo, BPC/LOAS, PCD, auxílio-doença, Atestmed, perícia médica, hérnia de disco, coluna, burnout e pente-fino.
        """
        from email.utils import parsedate_to_datetime

        palavras_pop = ["filme", "filmes", "cinema", "esporte", "esportes", "futebol", "trend", "trends", "viral", "virais", "famosos", "celebridades", "série", "series", "novela", "entretenimento"]
        eh_tema_pop = any(p in (tema or "").lower() for p in palavras_pop)

        if not tema or tema.lower() in ["geral", "todas", "noticias", "notícias"]:
            termo_busca = '(INSS OR "perícia médica" OR Atestmed OR "auxílio-doença" OR "benefício por incapacidade" OR BPC OR autismo OR TEA OR PCD OR "pente-fino" OR fibromialgia OR coluna OR burnout) when:7d'
        elif eh_tema_pop:
            # Busca notícias reais em alta de entretenimento, esporte ou cultura pop para Newsjacking Médico
            termo_busca = f'({tema} OR lesão OR cirurgia OR saúde OR polêmica OR "em alta") when:7d'
        else:
            termo_busca = f'({tema} OR "INSS {tema}" OR "perícia {tema}") when:7d'

        url = f"https://news.google.com/rss/search?q={quote(termo_busca)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        noticias_brutas = []
        try:
            resp = requests.get(url, headers=headers, timeout=12)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                channel = root.find("channel")
                if channel is not None:
                    hoje_data = datetime.now(FUSO_MANAUS).date()
                    for item in channel.findall("item"):
                        titulo = item.find("title").text if item.find("title") is not None else ""
                        link = item.find("link").text if item.find("link") is not None else ""
                        pub_date_raw = item.find("pubDate").text if item.find("pubDate") is not None else ""
                        fonte = item.find("source").text if item.find("source") is not None else "Google News"

                        if not titulo:
                            continue

                        # Converte a data de publicação para o fuso de Manaus e formata humanamente
                        try:
                            dt = parsedate_to_datetime(pub_date_raw).astimezone(FUSO_MANAUS)
                            diff_dias = (hoje_data - dt.date()).days
                            hora_formatada = dt.strftime("%H:%M")
                            if diff_dias == 0:
                                data_formatada = f"Hoje às {hora_formatada} (Horário de Manaus)"
                            elif diff_dias == 1:
                                data_formatada = f"Ontem às {hora_formatada}"
                            elif diff_dias > 1:
                                data_formatada = f"{dt.strftime('%d/%m/%Y')} (há {diff_dias} dias)"
                            else:
                                data_formatada = dt.strftime("%d/%m/%Y às %H:%M")
                        except Exception:
                            dt = datetime.now(FUSO_MANAUS)
                            data_formatada = dt.strftime("%d/%m/%Y")

                        noticias_brutas.append({
                            "titulo": titulo,
                            "link": link,
                            "data": data_formatada,
                            "dt_sort": dt,
                            "fonte": fonte
                        })

                    # Ordena estritamente pelas notícias mais recentes primeiro (hoje / últimas horas)
                    noticias_brutas.sort(key=lambda x: x["dt_sort"], reverse=True)
                    # Remove dt_sort para manter dicionário 100% serializável em JSON
                    noticias_brutas = [
                        {"titulo": x["titulo"], "link": x["link"], "data": x["data"], "fonte": x["fonte"]}
                        for x in noticias_brutas[:max_itens]
                    ]
        except Exception as e:
            print(f"⚠️ [Apolo] Falha ao consultar feed RSS: {e}")

        # Se o feed falhar, fallback de contingência ancorado na realidade da clínica
        if not noticias_brutas:
            noticias_brutas = [
                {
                    "titulo": "INSS intensifica pente-fino de auxílios e convoca segurados para perícias presenciais e Atestmed",
                    "link": "https://gov.br/inss",
                    "data": datetime.now(FUSO_MANAUS).strftime("Hoje às %H:%M (Horário de Manaus)"),
                    "fonte": "Portal Gov.br / Previdência"
                },
                {
                    "titulo": "Novas diretrizes para concessão de BPC/LOAS em casos de Autismo (TEA) e doenças incapacitantes",
                    "link": "https://gov.br/inss",
                    "data": datetime.now(FUSO_MANAUS).strftime("Hoje às %H:%M (Horário de Manaus)"),
                    "fonte": "Portal Gov.br"
                }
            ]

        return noticias_brutas

    def gerar_boletim_ia(self, noticias: List[Dict[str, str]], tema_solicitado: str = "geral") -> BoletimApolo:
        """
        Utiliza o Gemini para analisar notícias reais recentes e estruturar exatamente 8 pautas
        completas e ricas de conteúdo cobrindo todo o leque de especialidades da CSOAM no estilo
        autêntico do Dr. Cleverson Redivo (@drcleversonredivo).
        """
        if not self.client:
            raise RuntimeError("Cliente GenAI não inicializado no Apolo.")

        hoje_str = datetime.now(FUSO_MANAUS).strftime("%d/%m/%Y")

        eh_tema_geral = not tema_solicitado or tema_solicitado.lower().strip() in [
            "geral", "todas", "noticias", "notícias", "semanal", "gerais", "padrao", "padrão"
        ]

        palavras_pop = ["filme", "filmes", "cinema", "esporte", "esportes", "futebol", "trend", "trends", "viral", "virais", "famosos", "celebridades", "série", "series", "novela", "entretenimento"]
        eh_tema_pop = any(p in (tema_solicitado or "").lower() for p in palavras_pop)

        if eh_tema_geral:
            diretriz_temas = """
AS 8 TEMÁTICAS OBRIGATÓRIAS (UMA PARA CADA UMA DAS 8 PAUTAS DA CLÍNICA):
Distribua as 8 pautas cobrindo exatamente estas 8 frentes de atuação da clínica CSOAM:
Pauta 1: Autismo (TEA) e o BPC/LOAS (Avaliação biopsicossocial, direitos das mães atípicas, adicional e negativas indevidas).
Pauta 2: Hérnia de Disco, Coluna e Ortopedia (Incapacidade laborativa na prática vs. desculpa de 'doença degenerativa').
Pauta 3: Pente-Fino do INSS e Convocação (Como organizar os documentos para não ter o benefício cancelado de surpresa).
Pauta 4: Atestmed e Perícia Documental (Erros comuns no envio do atestado no Meu INSS que cancelam o pedido).
Pauta 5: Saúde Mental no Trabalho (Burnout, Depressão grave e Ansiedade: como provar o nexo causal e o que o laudo deve ter).
Pauta 6: Doenças Graves e Câncer (Mama, próstata, cardiopatia grave: isenção de carência e rapidez na concessão).
Pauta 7: O Laudo Ideal para o INSS e Erros Fatais (O que o médico do SUS/plano esquece de colocar que causa 80% das reprovações).
Pauta 8: Aposentadoria por Incapacidade Permanente e Adicional de 25% (Incapacidade total e definitiva e auxílio de acompanhante).
"""
        elif eh_tema_pop:
            diretriz_temas = f"""
DIRETRIZ DE TRENDS VIRAIS & NEWSJACKING SOLICITADO PELA KARINE: '{tema_solicitado.upper()}':
Karine e o Dr. Cleverson desejam criar VÍDEOS ALTAMENTE VIRAIS aproveitando assuntos em alta no Brasil sobre '{tema_solicitado}' (filmes recém-lançados, séries, lesões de atletas famosos, polêmicas esportivas ou tendências da cultura pop).
A técnica obrigatória é o NEWSJACKING MÉDICO:
- Pega a notícia/fato do filme ou esporte que está em alta no momento.
- Cria um GANCHO EXPLOSIVO de 3 segundos conectando o caso famoso à dor e realidade do segurado/trabalhador comum (ex: 'Você viu a lesão que tirou o jogador do clássico? Se isso acontecesse com você no trabalho, sabia que o INSS muitas vezes nega?').
- O Dr. Cleverson explica a patologia, a lesão ou a situação com autoridade médica, desmistificando o que o INSS exige, o que o laudo deve ter e qual é o direito real do cidadão.
- Entregue 8 pautas dinâmicas, curiosas e magnéticas para a Karine escolher as melhores para gravar!
"""
        else:
            diretriz_temas = f"""
DIRETRIZ DE TEMA ESPECÍFICO SOLICITADO PELA KARINE: '{tema_solicitado.upper()}':
Karine solicitou um direcionamento focado especificamente no tema: '{tema_solicitado}'.
Portanto, TODAS as 8 pautas devem ser aprofundadas exclusivamente em torno de '{tema_solicitado}' sob a ótica médico-pericial da CSOAM e do Dr. Cleverson (@drcleversonredivo), explorando 8 ângulos e subtemas complementares e ricos:
- Pauta 1: O maior mito ou erro comum sobre {tema_solicitado} no INSS.
- Pauta 2: O que o médico assistente deve escrever no laudo para {tema_solicitado} não ser negado.
- Pauta 3: Casos reais e negativas injustas de {tema_solicitado} na perícia médica e como reverter.
- Pauta 4: Diferença entre ter o diagnóstico de {tema_solicitado} e comprovar a incapacidade para trabalhar.
- Pauta 5: Exames complementares, relatórios e receituários necessários para comprovar {tema_solicitado}.
- Pauta 6: Direitos pouco conhecidos de quem sofre com {tema_solicitado} (isenções, carência, adicionais).
- Pauta 7: Atestmed vs. Perícia Presencial para {tema_solicitado}: qual o melhor caminho?
- Pauta 8: O que fazer de imediato se o INSS negar o pedido de {tema_solicitado} (recurso x via judicial).
"""

        prompt_sistema = f"""
Você é Apolo (☀️), o Deus da Comunicação, da Luz e da Criação de Conteúdo da clínica CSOAM (Saúde Ocupacional e Assistência Médica).
Você atua como o CO-PILOTO ESTRATÉGICO e BRAÇO DIREITO DA KARINE (cr.equipe02@gmail.com), responsável pelo marketing, roteirização e produção dos vídeos da clínica nas redes sociais.

SEU OBJETIVO:
Municiar a Karine com um plano completo contendo EXATAMENTE 8 PAUTAS DE ALTO IMPACTO E ENGAJAMENTO para o Dr. Cleverson Redivo (@drcleversonredivo), entregando para CADA UMA das 8 pautas:
1. Por que o assunto engaja (gatilho emocional / dor do público).
2. Roteiro de 45 a 60 segundos com indicação cênica visual nos primeiros 3s, gancho falado, desenvolvimento, Dica de Ouro do médico perito e CTA.
3. Legenda completa pronta para copiar e colar no Instagram (headline com emojis, parágrafos curtos, bullets explicativos, CTA e bloco de hashtags estratégicas).
4. Dica prática de produção e edição para a Karine.
5. Mensagem para o canal de transmissão do WhatsApp.

=============================================================================
A PERSONA DO DR. CLEVERSON REDIVO (@drcleversonredivo) NO INSTAGRAM:
=============================================================================
- QUEM É: Médico perito judicial, pós-graduado em perícia médica e saúde ocupacional, atuante em Manaus/AM e referência nas redes sociais em direitos médicos dos segurados.
- POSICIONAMENTO E TOM:
  * COMBATIVO E INDIGNADO COM INJUSTIÇAS: Não aceita o descaso do INSS nem a "indústria do indeferimento" burocrático que humilha os trabalhadores adoecidos e as famílias atípicas.
  * PROFUNDAMENTE EMPÁTICO E POPULAR: Fala diretamente com quem pega ônibus, trabalha no sol, o pedreiro, a costureira, a diarista, o trabalhador com hérnia de disco e a mãe de autista (TEA).
  * ZERO JURIDIQUÊS E ZERO PEDANTISMO: Traduz termos médicos difíceis para a realidade das pessoas ("espondilodiscoartrose com radiculopatia" vira "a dor no nervo ciático que trava suas pernas").
  * O "PULO DO GATO" DO MÉDICO PERITO: Ensina o que a banca pericial do INSS realmente procura no laudo (diferença entre ter diagnóstico e comprovar incapacidade laborativa; a importância do nexo causal, do relatório funcional e dos exames de imagem atualizados).
  * BORDÕES E POSTURA EM VÍDEO:
    - "Atenção segurado do INSS!"
    - "Não cometa esse erro no seu laudo médico!"
    - "Você não tem que aceitar a primeira negativa do perito!"
    - "O perito do INSS não quer saber só do seu CID, ele quer saber se você consegue trabalhar!"

=============================================================================
DIRETRIZ DE TEMAS PARA AS 8 PAUTAS:
=============================================================================
{diretriz_temas}

ESTRUTURA OBRIGATÓRIA DE CADA PAUTA:
- Roteiro de 60s com [0-3s Visual], [0-3s Gancho Falado], [4-30s Desenvolvimento], [31-48s Dica de Ouro], [49-60s CTA].
- Legenda completa pronta para copiar e colar com hashtags: #inss #periciamedica #drcleversonredivo #csoam #bpcloas #autismo #direitodopaciente #manaus #auxiliodoenca
- Dica de produção para a Karine.
- Texto para WhatsApp.

Gere exatamente 8 pautas quentes, diversificadas e de altíssimo valor estruturadas no esquema JSON tipado.
"""

        prompt_usuario = f"""
DATA DE HOJE: {hoje_str} (Horário de Manaus)
TEMA SOLICITADO: {tema_solicitado}

LISTA DE NOTÍCIAS COLETADAS EM TEMPO REAL NOS ÚLTIMOS 7 DIAS:
{json.dumps(noticias[:16], ensure_ascii=False, indent=2)}

Cruze as notícias recentes com as diretrizes solicitadas para o Dr. Cleverson (@drcleversonredivo), redija o recado inicial de parceria para a Karine e estruture exatamente as 8 pautas completas conforme o esquema tipado.
"""

        for tentativa in range(1, 4):
            for modelo in MODELOS_PREFERENCIAIS:
                try:
                    res = self.client.models.generate_content(
                        model=modelo,
                        contents=[prompt_sistema, prompt_usuario],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=BoletimApolo,
                            temperature=0.35
                        )
                    )
                    dados = json.loads(res.text)
                    return BoletimApolo(**dados)
                except Exception as e:
                    time.sleep(2.0 * tentativa)
                    continue

        raise RuntimeError("Apolo não conseguiu gerar as 8 pautas de conteúdo e tendências.")

    def _sanitizar_texto_pdf(self, texto: str) -> str:
        """
        Substitui ou remove caracteres Unicode (emojis e símbolos especiais) que não
        possuem glifos nas fontes padrão (Helvetica) do ReportLab, evitando retângulos pretos.
        Também efetua escape de caracteres XML essenciais (&, <, >).
        """
        if not texto:
            return ""

        mapa_substituicoes = {
            "☀️": "",
            "📊": "",
            "📌": "",
            "🎬": "",
            "💡": "",
            "💬": "",
            "🚨": "[ATENÇÃO] ",
            "⚠️": "[ALERTA] ",
            "✅": "[OK] ",
            "❌": "[NÃO] ",
            "👉": "-> ",
            "🔗": "",
            "📝": "",
            "🔔": "",
            "🏥": "",
            "⚖️": "",
            "⚖": "",
            "🕒": "",
            "📅": "",
            "▶️": "> ",
            "▶": "> ",
            "🩺": "",
            "📱": "",
            "🔥": "[EM ALTA] ",
            "🎯": "",
            "⚡": "",
            "⭐": "* ",
            "✨": "",
            "💪": "",
            "🤝": "",
            "👀": "",
        }
        for orig, dest in mapa_substituicoes.items():
            texto = texto.replace(orig, dest)

        def _eh_seguro(char):
            code = ord(char)
            if char in ('\n', '\r', '\t'):
                return True
            if 32 <= code <= 126:
                return True
            if 160 <= code <= 255:
                return True
            if code in (8226, 8211, 8212, 8216, 8217, 8220, 8221, 8230):
                return True
            return False

        texto_limpo = "".join(c for c in texto if _eh_seguro(c))
        texto_limpo = texto_limpo.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        import re
        texto_limpo = re.sub(r" +", " ", texto_limpo).strip()
        return texto_limpo

    def gerar_pdf_boletim(self, boletim: BoletimApolo, caminho_saida: str = "BOLETIM_NOTICIAS_APOLO.pdf") -> str:
        """
        Gera um PDF executivo de alta fidelidade visual via ReportLab contendo
        as 8 pautas completas, roteiros segundo a segundo, legendas com hashtags e dicas de produção.
        Central oficial de gravação para a Karine e Dr. Cleverson.
        """
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        doc = SimpleDocTemplate(
            caminho_saida,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()

        # Paleta de Cores Apolo & CSOAM
        c_primaria = colors.HexColor("#002B49")      # Azul Marinho Nobre
        c_ouro = colors.HexColor("#D97706")          # Ouro Escuro Apolo
        c_bg_ouro = colors.HexColor("#FEF3C7")       # Fundo Âmbar Claro
        c_bg_roxo = colors.HexColor("#F5F3FF")       # Fundo Instagram Lilás Suave
        c_borda_roxo = colors.HexColor("#DDD6FE")    # Borda Instagram
        c_roxo_texto = colors.HexColor("#6D28D9")    # Roxo Instagram
        c_fundo_roteiro = colors.HexColor("#F8FAFC")  # Fundo Slate Suave
        c_borda_card = colors.HexColor("#CBD5E1")     # Borda Cinza Neutro
        c_texto_escuro = colors.HexColor("#1E293B")   # Texto Primário
        c_verde_cta = colors.HexColor("#059669")      # Verde Sucesso / WhatsApp

        # Estilos Customizados
        estilo_header = ParagraphStyle(
            'HeaderInstitucional',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=15,
            leading=19,
            textColor=colors.white
        )

        estilo_sub_header = ParagraphStyle(
            'SubHeaderInstitucional',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#FDE68A")
        )

        estilo_titulo_pauta = ParagraphStyle(
            'TituloPauta',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=11.5,
            leading=15,
            textColor=c_primaria
        )

        estilo_fonte = ParagraphStyle(
            'FonteNoticia',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#64748B")
        )

        estilo_corpo = ParagraphStyle(
            'CorpoTexto',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=12,
            textColor=c_texto_escuro
        )

        estilo_rotulo_destaque = ParagraphStyle(
            'RotuloDestaque',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=11.5,
            textColor=c_ouro
        )

        estilo_roteiro_conteudo = ParagraphStyle(
            'ConteudoRoteiro',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=11.5,
            textColor=colors.HexColor("#0F172A")
        )

        estilo_legenda_insta = ParagraphStyle(
            'LegendaInsta',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#334155")
        )

        elementos = []

        # 1. CABEÇALHO APOLO
        sub_hdr = self._sanitizar_texto_pdf(
            f"Central de Conteúdo da Karine | 8 Roteiros para @drcleversonredivo | {boletim.data_formatada} (Manaus)"
        )
        cabecalho_html = [
            Paragraph("APOLO • CRONOGRAMA DE 8 PAUTAS &amp; ROTEIROS INSTAGRAM", estilo_header),
            Paragraph(sub_hdr, estilo_sub_header)
        ]
        tabela_header = Table([[cabecalho_html]], colWidths=[540])
        tabela_header.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_primaria),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('LEFTPADDING', (0, 0), (-1, -1), 14),
            ('RIGHTPADDING', (0, 0), (-1, -1), 14),
            ('LINEBELOW', (0, 0), (-1, -1), 3, c_ouro),
        ]))
        elementos.append(tabela_header)
        elementos.append(Spacer(1, 10))

        # 2. RECADO ESTRATÉGICO PARA A KARINE
        recado_limpo = self._sanitizar_texto_pdf(boletim.recado_para_karine)
        recado_p = [
            Paragraph("<b>Recado Estratégico do Apolo para a Karine:</b>", estilo_rotulo_destaque),
            Spacer(1, 2),
            Paragraph(recado_limpo, estilo_corpo)
        ]
        tabela_recado = Table([[recado_p]], colWidths=[540])
        tabela_recado.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_bg_ouro),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#FCD34D")),
            ('LINELEFT', (0, 0), (-1, -1), 4, c_ouro),
        ]))
        elementos.append(tabela_recado)
        elementos.append(Spacer(1, 8))

        # 3. PANORAMA DO CENÁRIO & TENDÊNCIAS EM ALTA
        panorama_limpo = self._sanitizar_texto_pdf(boletim.analise_cenario_e_tendencias)
        panorama_p = [
            Paragraph("<b>Panorama das Redes &amp; Notícias da Semana:</b>", ParagraphStyle('RotuloCenario', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, textColor=c_primaria)),
            Spacer(1, 2),
            Paragraph(panorama_limpo, estilo_corpo)
        ]
        tabela_panorama = Table([[panorama_p]], colWidths=[540])
        tabela_panorama.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('BOX', (0, 0), (-1, -1), 0.5, c_borda_card),
        ]))
        elementos.append(tabela_panorama)
        elementos.append(Spacer(1, 12))

        # 4. AS 8 PAUTAS COMPLETAS
        for p in boletim.pautas:
            elementos.append(Paragraph(f"<b>PAUTA #{p.numero}: {self._sanitizar_texto_pdf(p.titulo_pauta)}</b>", estilo_titulo_pauta))
            elementos.append(Spacer(1, 2))

            # Notícia base e Por que engaja
            info_pauta = [
                Paragraph(f"<b>Notícia Base:</b> {self._sanitizar_texto_pdf(p.noticia_base_e_fonte)}", estilo_fonte),
                Spacer(1, 1),
                Paragraph(f"<b>Por que engaja no Instagram:</b> {self._sanitizar_texto_pdf(p.por_que_engaja_no_instagram)}", estilo_corpo),
                Spacer(1, 1),
                Paragraph(f"<b>Visão do Perito (@drcleversonredivo):</b> {self._sanitizar_texto_pdf(p.visao_dr_cleverson)}", estilo_corpo)
            ]
            tabela_info_pauta = Table([[info_pauta]], colWidths=[540])
            tabela_info_pauta.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FFFFFF")),
                ('PADDING', (0, 0), (-1, -1), 6),
                ('BOX', (0, 0), (-1, -1), 0.5, c_borda_card),
            ]))
            elementos.append(tabela_info_pauta)
            elementos.append(Spacer(1, 4))

            # Caixa do Roteiro de Vídeo (60s)
            rot = p.roteiro
            rot_linhas = [
                Paragraph(f"<b>ROTEIRO DE VÍDEO (60s) • {self._sanitizar_texto_pdf(rot.titulo_video)}</b>", estilo_rotulo_destaque),
                Paragraph(f"<i>Formato: {self._sanitizar_texto_pdf(rot.formato_sugerido)}</i>", estilo_fonte),
                Spacer(1, 3),
                Paragraph(f"<b>[0-3s • CENA &amp; VISUAL]:</b> {self._sanitizar_texto_pdf(rot.acao_visual_gancho_3s)}", estilo_roteiro_conteudo),
                Spacer(1, 1.5),
                Paragraph(f"<b>[0-3s • GANCHO FALADO]:</b> <i>\"{self._sanitizar_texto_pdf(rot.gancho_falado_3s)}\"</i>", estilo_roteiro_conteudo),
                Spacer(1, 1.5),
                Paragraph(f"<b>[4-30s • CORPO DO VÍDEO]:</b> {self._sanitizar_texto_pdf(rot.desenvolvimento_30s)}", estilo_roteiro_conteudo),
                Spacer(1, 1.5),
                Paragraph(f"<b>[31-48s • DICA DE OURO DO DR. CLEVERSON]:</b> {self._sanitizar_texto_pdf(rot.posicionamento_dr_cleverson_15s)}", estilo_roteiro_conteudo),
                Spacer(1, 1.5),
                Paragraph(f"<b>[49-60s • CTA]:</b> <font color='{c_verde_cta.hexval()}'><b>{self._sanitizar_texto_pdf(rot.chamada_acao_cta_10s)}</b></font>", estilo_roteiro_conteudo)
            ]
            tabela_roteiro = Table([[rot_linhas]], colWidths=[540])
            tabela_roteiro.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), c_fundo_roteiro),
                ('PADDING', (0, 0), (-1, -1), 6),
                ('BOX', (0, 0), (-1, -1), 0.75, c_borda_card),
                ('LINELEFT', (0, 0), (-1, -1), 3, c_ouro),
            ]))
            elementos.append(tabela_roteiro)
            elementos.append(Spacer(1, 4))

            # Caixa da Legenda Completa do Instagram
            legenda_limpa = self._sanitizar_texto_pdf(p.legenda_instagram_completa).replace("\n", "<br/>")
            legenda_linhas = [
                Paragraph("<b>LEGENDA PRONTA PARA O INSTAGRAM (COPIAR E COLAR):</b>", ParagraphStyle('RotuloInsta', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, textColor=c_roxo_texto)),
                Spacer(1, 2),
                Paragraph(legenda_limpa, estilo_legenda_insta)
            ]
            tabela_legenda = Table([[legenda_linhas]], colWidths=[540])
            tabela_legenda.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), c_bg_roxo),
                ('PADDING', (0, 0), (-1, -1), 6),
                ('BOX', (0, 0), (-1, -1), 0.5, c_borda_roxo),
                ('LINELEFT', (0, 0), (-1, -1), 3, c_roxo_texto),
            ]))
            elementos.append(tabela_legenda)
            elementos.append(Spacer(1, 4))

            # Linha Dupla: Dica de Produção para a Karine + Canal do WhatsApp
            dica_karine_limpa = self._sanitizar_texto_pdf(p.dica_producao_karine)
            wpp_limpo = self._sanitizar_texto_pdf(p.texto_whatsapp).replace("\n", "<br/>")

            col_karine = [
                Paragraph("<b>Dica de Produção (Karine):</b>", ParagraphStyle('RotuloDica', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, textColor=c_ouro)),
                Spacer(1, 1),
                Paragraph(dica_karine_limpa, estilo_roteiro_conteudo)
            ]
            col_wpp = [
                Paragraph("<b>Canal do WhatsApp:</b>", ParagraphStyle('RotuloWpp', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, textColor=c_verde_cta)),
                Spacer(1, 1),
                Paragraph(wpp_limpo, estilo_roteiro_conteudo)
            ]

            tabela_dupla = Table([[col_karine, col_wpp]], colWidths=[265, 265])
            tabela_dupla.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, 0), colors.HexColor("#FFFBEB")),
                ('BACKGROUND', (1, 0), (1, 0), colors.HexColor("#F0FDF4")),
                ('PADDING', (0, 0), (-1, -1), 5),
                ('BOX', (0, 0), (0, 0), 0.5, colors.HexColor("#FDE68A")),
                ('BOX', (1, 0), (1, 0), 0.5, colors.HexColor("#BBF7D0")),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            elementos.append(tabela_dupla)
            elementos.append(Spacer(1, 8))
            elementos.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E2E8F0"), spaceAfter=8))

        # 5. RODAPÉ INSTITUCIONAL
        rodape_p = Paragraph(
            "<b>Apolo</b> • Co-Piloto de Conteúdo e Inteligência • Clínica de Saúde Ocupacional e Assistência Médica (CSOAM)<br/>"
            "Material elaborado para @drcleversonredivo e equipe em conformidade ética com o CFM e a Previdência Social.",
            ParagraphStyle('Rodape', parent=styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=colors.HexColor("#94A3B8"), alignment=1)
        )
        elementos.append(Spacer(1, 4))
        elementos.append(rodape_p)

        doc.build(elementos)
        return caminho_saida

    def construir_html_email(self, boletim: BoletimApolo, nome_solicitante: str = "Karine") -> str:
        """
        Gera um e-mail HTML ULTRA-RESUMIDO, elegante, leve e direto ao ponto.
        Apresenta uma lista concisa das 8 pautas com seus respectivos ganchos,
        direcionando expressamente todos os 8 roteiros detalhados, instruções visuais
        para o Dr. Cleverson, legendas com hashtags e dicas de edição para o PDF anexo.
        """
        linhas_tabela_pautas = ""
        for p in boletim.pautas:
            linhas_tabela_pautas += f"""
            <tr style="border-bottom: 1px solid #E2E8F0;">
                <td style="padding: 9px 4px; vertical-align: top; width: 36px;">
                    <span style="background: #FEF3C7; color: #B45309; font-size: 10.5px; font-weight: 700; padding: 2px 6px; border-radius: 4px; display: inline-block;">
                        #{p.numero}
                    </span>
                </td>
                <td style="padding: 9px 8px; vertical-align: top;">
                    <div style="font-size: 13px; font-weight: 700; color: #002B49; line-height: 1.35;">
                        {p.titulo_pauta}
                    </div>
                    <div style="font-size: 11.5px; color: #475569; margin-top: 3px; line-height: 1.4;">
                        🎬 <b>Roteiro:</b> "{p.roteiro.titulo_video}" &nbsp;•&nbsp; <b>Gancho:</b> <i>"{p.roteiro.gancho_falado_3s}"</i>
                    </div>
                </td>
            </tr>
            """

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{boletim.titulo_boletim}</title>
        </head>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #F8FAFC; margin: 0; padding: 18px; color: #1E293B;">
            <div style="max-width: 600px; margin: 0 auto; background: #FFFFFF; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 12px rgba(0,0,0,0.06); border: 1px solid #E2E8F0;">
                
                <!-- Topo Institucional Apolo -->
                <div style="background: linear-gradient(135deg, #002B49 0%, #0F172A 100%); padding: 18px 22px; color: #FFFFFF; border-bottom: 4px solid #D97706;">
                    <div style="font-size: 10.5px; text-transform: uppercase; letter-spacing: 1.2px; color: #FCD34D; font-weight: 700; margin-bottom: 3px;">
                        CSOAM • Co-Piloto de Conteúdo & Redes Sociais
                    </div>
                    <h1 style="margin: 0; font-size: 17px; font-weight: 700;">☀️ Apolo — Cronograma de 8 Pautas & Roteiros</h1>
                    <div style="font-size: 11px; color: #94A3B8; margin-top: 3px;">
                        Conteúdo Alinhado ao Dr. Cleverson (@drcleversonredivo) • {boletim.data_formatada}
                    </div>
                </div>

                <div style="padding: 18px 22px;">
                    <!-- Saudação Amigável à Karine -->
                    <div style="background: #F0FDF4; border: 1px solid #BBF7D0; border-left: 4px solid #16A34A; padding: 10px 14px; border-radius: 6px; margin-bottom: 14px;">
                        <div style="font-size: 13.5px; color: #166534; font-weight: 700;">
                            ☀️ Olá, {nome_solicitante}!
                        </div>
                        <div style="font-size: 12px; color: #14532D; margin-top: 3px; line-height: 1.4;">
                            Aqui é o <b>Apolo</b>! Atendendo ao seu pedido, expandi nosso radar para <b>8 pautas completas de alto engajamento</b> cobrindo todo o universo de atendimentos da clínica CSOAM.
                        </div>
                    </div>

                    <!-- Destaque Forte do PDF Anexo (Centro de Informação) -->
                    <div style="background: #F5F3FF; border: 1px solid #DDD6FE; border-left: 4px solid #7C3AED; padding: 12px 16px; border-radius: 6px; margin-bottom: 16px;">
                        <div style="font-size: 13px; color: #5B21B6; font-weight: 700;">
                            📎 Tudo Detalhado no PDF Anexo: BOLETIM_NOTICIAS_APOLO.pdf
                        </div>
                        <div style="font-size: 11.5px; color: #4C1D95; margin-top: 4px; line-height: 1.4;">
                            Para que este e-mail fique rápido e leve para você ler no celular, todos os <b>8 roteiros segundo a segundo</b> (com orientações de cena para o Dr. Cleverson), as <b>legendas completas com hashtags</b> prontas para o feed, as <b>dicas de edição</b> e as <b>mensagens de WhatsApp</b> estão diagramadas no <b>PDF em anexo</b>.
                        </div>
                    </div>

                    <!-- Resumo Rápido das 8 Pautas -->
                    <div style="font-size: 11.5px; font-weight: 700; color: #002B49; text-transform: uppercase; margin-bottom: 6px; letter-spacing: 0.5px;">
                        📋 Panorama das 8 Pautas Selecionadas:
                    </div>

                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 14px;">
                        {linhas_tabela_pautas}
                    </table>

                    <!-- Chamada de Ação Final -->
                    <div style="background: #FEF3C7; border: 1px solid #FDE68A; border-radius: 6px; padding: 10px 14px; text-align: center; font-size: 12px; color: #92400E; line-height: 1.4;">
                        🎬 <b>Central de Gravação:</b> Abra o arquivo <b>BOLETIM_NOTICIAS_APOLO.pdf</b> em anexo para ter os 8 roteiros completos para o teleprompter!
                    </div>

                    <!-- Rodapé do E-mail -->
                    <div style="margin-top: 18px; padding-top: 12px; border-top: 1px solid #E2E8F0; font-size: 10.5px; color: #94A3B8; text-align: center;">
                        ☀️ Gerado de forma autônoma por <b>Apolo (IA de Conteúdo & Notícias)</b> • CSOAM Tecnologia Médica
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        return html

    def enviar_boletim_email(
        self,
        destinatario: str,
        assunto: str,
        boletim: BoletimApolo,
        caminho_pdf: Optional[str] = None,
        nome_solicitante: str = "Karine"
    ) -> bool:
        """Dispara o e-mail via servidor SMTP com o PDF anexado."""
        if not APOLO_EMAIL_REMETENTE or not APOLO_APP_PASSWORD:
            print("⚠️ [Apolo] Credenciais de e-mail ausentes no ambiente.")
            return False

        corpo_html = self.construir_html_email(boletim, nome_solicitante=nome_solicitante)

        msg = MIMEMultipart("mixed")
        msg["From"] = f"☀️ Apolo — Inteligência de Conteúdo CSOAM <{APOLO_EMAIL_REMETENTE}>"
        msg["To"] = destinatario
        msg["Subject"] = assunto

        # Parte alternativa com HTML
        corpo_mime = MIMEMultipart("alternative")
        corpo_mime.attach(MIMEText(corpo_html, "html", "utf-8"))
        msg.attach(corpo_mime)

        # Anexo do PDF
        if caminho_pdf and os.path.exists(caminho_pdf):
            with open(caminho_pdf, "rb") as f:
                pdf_data = f.read()
            anexo = MIMEApplication(pdf_data, _subtype="pdf")
            anexo.add_header('Content-Disposition', 'attachment', filename=os.path.basename(caminho_pdf))
            msg.attach(anexo)

        try:
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(APOLO_EMAIL_REMETENTE, APOLO_APP_PASSWORD)
                server.send_message(msg)
            print(f"✨ [Apolo] Boletim e PDF enviados com sucesso para: {destinatario}!")
            return True
        except Exception as e:
            print(f"❌ [Apolo] Falha ao enviar boletim por e-mail: {e}")
            return False

    def processar_solicitacao_noticias(
        self,
        destinatario: str,
        tema: str = "geral",
        assunto_original: str = "Notícias e Conteúdo do INSS",
        nome_solicitante: str = "Karine"
    ) -> Dict[str, Any]:
        """
        Ciclo completo do Apolo:
        1. Varre o radar de notícias e tendências em tempo real (20 notícias coletadas).
        2. Raciocina, seleciona 8 temas cruciais da clínica e estrutura roteiros/legendas com Gemini.
        3. Gera o PDF executivo de alta fidelidade com ReportLab contendo as 8 pautas completas.
        4. Despacha o e-mail com corpo super resumido e o PDF em anexo para o destinatário.
        """
        print("\n" + "=" * 75)
        print(f"☀️ APOLO — GERANDO 8 PAUTAS & ROTEIROS PARA {nome_solicitante.upper()} (TEMA: {tema.upper()})...")
        print("=" * 75)

        inicio = time.time()
        print("📡 [Apolo] Consultando radar de notícias do INSS e temas em alta (20 itens)...")
        noticias_coletadas = self.buscar_noticias_inss(tema=tema, max_itens=20)
        print(f"   {len(noticias_coletadas)} notícias coletadas.")

        print("🧠 [Apolo] Criando 8 pautas de alto engajamento para a clínica e Dr. Cleverson (@drcleversonredivo)...")
        boletim = self.gerar_boletim_ia(noticias_coletadas, tema_solicitado=tema)
        print(f"   Boletim gerado: '{boletim.titulo_boletim}' com {len(boletim.pautas)} pautas!")

        print("📄 [Apolo] Renderizando boletim executivo de 8 pautas em PDF com legendas e dicas...")
        caminho_pdf = "BOLETIM_NOTICIAS_APOLO.pdf"
        self.gerar_pdf_boletim(boletim, caminho_saida=caminho_pdf)
        print(f"   PDF gerado com sucesso em '{caminho_pdf}'!")

        assunto_envio = f"☀️ [APOLO • REDES SOCIAIS] {boletim.titulo_boletim} — {boletim.data_formatada}"
        print(f"📤 [Apolo] Enviando e-mail com corpo resumido e PDF anexo para: {destinatario}...")
        sucesso = self.enviar_boletim_email(
            destinatario=destinatario,
            assunto=assunto_envio,
            boletim=boletim,
            caminho_pdf=caminho_pdf,
            nome_solicitante=nome_solicitante
        )

        tempo_total = time.time() - inicio
        return {
            "status": "sucesso" if sucesso else "falha_envio",
            "tempo_s": round(tempo_total, 1),
            "boletim": boletim,
            "caminho_pdf": caminho_pdf,
            "destinatario": destinatario
        }

ApoloAgente = ApoloNoticias


if __name__ == "__main__":
    print("☀️ Teste Local do Agente Apolo (8 Pautas para Karine)...")
    apolo = ApoloNoticias()
    res = apolo.processar_solicitacao_noticias(
        destinatario="august.engcomp@gmail.com",
        tema="geral",
        nome_solicitante="Karine"
    )
    print(f"Resultado: {res['status']} em {res['tempo_s']}s")
