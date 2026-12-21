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
import re
import json
import time
import threading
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

def carregar_memoria_apolo() -> Dict[str, Any]:
    """Carrega o arquivo de memória e diretrizes editoriais do Apolo."""
    caminho = os.path.join(os.path.dirname(__file__), "apolo_memory.json")
    if not os.path.exists(caminho):
        caminho = "apolo_memory.json"
    if os.path.exists(caminho):
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ [Apolo] Erro ao ler memória: {e}")
    return {}

def salvar_memoria_apolo(dados: Dict[str, Any]) -> bool:
    """Persiste dados na memória compartilhada do Apolo."""
    caminho = os.path.join(os.path.dirname(__file__), "apolo_memory.json")
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"⚠️ [Apolo] Erro ao gravar memória: {e}")
        return False

def obter_tema_preferencial() -> str:
    """Recupera o tema preferencial ativo configurado por Karine."""
    memoria = carregar_memoria_apolo()
    pref = memoria.get("preferencias_agendamento", {})
    return pref.get("tema_preferencial", "geral")

def obter_caminho_historico_envios() -> str:
    """Retorna o caminho do arquivo de histórico de envios do Apolo."""
    caminho = os.path.join(os.path.dirname(__file__), "apolo_historico_envios.json")
    if not os.path.exists(caminho):
        caminho = "apolo_historico_envios.json"
    return caminho

def obter_historico_envios_apolo() -> Dict[str, Any]:
    """Recupera o histórico persistido de comunicados do canal e boletins semanais."""
    caminho = obter_caminho_historico_envios()
    if os.path.exists(caminho):
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ [Apolo] Erro ao ler histórico de envios: {e}")
    return {"comunicados_canal": [], "boletins_semanais": []}

def salvar_historico_envios_apolo(dados: Dict[str, Any]) -> bool:
    """Persiste o histórico de envios do Apolo para garantir rotação e não-repetição."""
    caminho = os.path.join(os.path.dirname(__file__), "apolo_historico_envios.json")
    try:
        # Manter no máximo os últimos 60 comunicados de canal e últimos 20 boletins semanais
        if "comunicados_canal" in dados and len(dados["comunicados_canal"]) > 60:
            dados["comunicados_canal"] = dados["comunicados_canal"][-60:]
        if "boletins_semanais" in dados and len(dados["boletins_semanais"]) > 20:
            dados["boletins_semanais"] = dados["boletins_semanais"][-20:]
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"⚠️ [Apolo] Erro ao gravar histórico de envios: {e}")
        return False

def registrar_envio_comunicados_canal(comunicados: List[Any]) -> None:
    """Registra comunicados diários do canal recém-enviados no histórico anti-repetição."""
    try:
        historico = obter_historico_envios_apolo()
        hoje_str = datetime.now(FUSO_MANAUS).strftime("%d/%m/%Y")
        for com in comunicados:
            titulo = getattr(com, "titulo_tema", "") or ""
            texto = getattr(com, "texto_whatsapp_completo", "") or ""
            primeiras_linhas = [l.strip() for l in texto.split("\n") if l.strip()]
            resumo = " ".join(primeiras_linhas[:2])[:140] if primeiras_linhas else titulo
            historico.setdefault("comunicados_canal", []).append({
                "data": hoje_str,
                "titulo": titulo,
                "resumo": resumo
            })
        salvar_historico_envios_apolo(historico)
        print(f"📝 [Apolo] {len(comunicados)} comunicados diários registrados no histórico anti-repetição.")
    except Exception as e:
        print(f"⚠️ [Apolo] Falha ao registrar comunicados no histórico: {e}")

def registrar_envio_boletim_semanal(boletim: Any) -> None:
    """Registra boletim semanal de 8 pautas recém-enviado no histórico anti-repetição."""
    try:
        historico = obter_historico_envios_apolo()
        hoje_str = datetime.now(FUSO_MANAUS).strftime("%d/%m/%Y")
        pautas_titulos = []
        for p in getattr(boletim, "pautas", []):
            tit = getattr(p, "titulo_pauta", "") or ""
            if tit:
                pautas_titulos.append(tit)
        historico.setdefault("boletins_semanais", []).append({
            "data": hoje_str,
            "titulo_boletim": getattr(boletim, "titulo_boletim", "Boletim Semanal"),
            "pautas": pautas_titulos
        })
        salvar_historico_envios_apolo(historico)
        print(f"📝 [Apolo] Boletim semanal com {len(pautas_titulos)} pautas registrado no histórico anti-repetição.")
    except Exception as e:
        print(f"⚠️ [Apolo] Falha ao registrar boletim semanal no histórico: {e}")

def obter_foco_editorial_do_dia(data_dt: Optional[datetime] = None) -> Dict[str, str]:
    """
    Retorna a matriz de rotação editorial médica da CSOAM para o dia da semana (0=Seg até 6=Dom).
    Garante cobertura abrangente de todas as especialidades clínicas e periciais ao longo da semana.
    """
    if not data_dt:
        data_dt = datetime.now(FUSO_MANAUS)
    
    dia_sem = data_dt.weekday()  # 0 = Segunda, 1 = Terça, ..., 6 = Domingo
    
    cronograma = {
        0: {
            "dia_nome": "Segunda-feira",
            "pilar": "Prazos, Atestmed e Documentação Médica Inicial",
            "orientacao": "Erros cruciais no envio do atestado no Meu INSS, legibilidade, CRM, CID, data de início da incapacidade (DII) e prazos de 30 dias para recurso.",
            "exemplo_tema": "O detalhe no atestado médico do SUS que faz o Atestmed ser indeferido em 48 horas"
        },
        1: {
            "dia_nome": "Terça-feira",
            "pilar": "Coluna, Ortopedia e Lesões Ocupacionais",
            "orientacao": "Hérnia de disco, espondiloartrose, dores lombares, lesões de ombro/joelho e a falácia pericial do INSS de alegar 'apenas doença degenerativa'.",
            "exemplo_tema": "Hérnia de disco: como comprovar que a dor incapacita para o seu trabalho habitual, mesmo com laudo dizendo degenerativo"
        },
        2: {
            "dia_nome": "Quarta-feira",
            "pilar": "Saúde Mental, Burnout e Nexo Causal com o Trabalho",
            "orientacao": "Depressão grave, ansiedade incapacitante, Síndrome de Burnout, assédio moral, nexo causal e diferença crucial entre benefício comum (B31) e acidentário (B91).",
            "exemplo_tema": "Burnout e Depressão no INSS: o laudo psiquiátrico precisa detalhar a crise funcional, não basta só a receita de remédio preto"
        },
        3: {
            "dia_nome": "Quinta-feira",
            "pilar": "BPC/LOAS, Autismo (TEA) e Avaliação Biopsicossocial",
            "orientacao": "Direitos de crianças e adultos com TEA, Síndrome de Down, paralisia cerebral, avaliação social do CRAS/INSS, cálculo da renda per capita e laudos multidisciplinares.",
            "exemplo_tema": "BPC/LOAS para Autismo: por que o perito não pode avaliar só o exame clínico e é obrigado a fazer a análise biopsicossocial"
        },
        4: {
            "dia_nome": "Sexta-feira",
            "pilar": "Pente-Fino do INSS, Convocação e Defesa Prévia",
            "orientacao": "Cartas de convocação, revisão de benefícios mantidos há mais de 10 anos, cruzamento de dados da Receita Federal e como organizar a pasta de laudos para não perder o benefício.",
            "exemplo_tema": "Recebeu a carta do Pente-Fino do INSS? O passo a passo emergencial para não ter o pagamento suspenso no próximo mês"
        },
        5: {
            "dia_nome": "Sábado",
            "pilar": "Aposentadoria por Incapacidade Permanente e Doenças Graves",
            "orientacao": "Incapacidade permanente total, adicional de 25% para quem precisa de cuidador/acompanhante, isenção de carência para câncer, cardiopatia grave e Parkinson.",
            "exemplo_tema": "Adicional de 25% na aposentadoria por invalidez: quem tem direito e como comprovar a necessidade de assistência permanente"
        },
        6: {
            "dia_nome": "Domingo",
            "pilar": "Mitos & Verdades da Perícia Médica e Preparação do Segurado",
            "orientacao": "O que nunca dizer ou fazer no dia da perícia médica presencial, como se vestir, como responder às perguntas capciosas do perito e postura ética do paciente.",
            "exemplo_tema": "O que NÃO fazer na sala de perícia do INSS: os 3 erros de postura que levam o perito a achar que você está fingindo"
        }
    }
    
    return cronograma.get(dia_sem, cronograma[0])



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


class ComunicadoCanalWhatsApp(BaseModel):
    titulo_tema: str = Field(description="Título interno de identificação do comunicado (ex: Comunicado 1 - Coluna e Doença Degenerativa)")
    texto_whatsapp_completo: str = Field(description="Texto integral 100% formatado para o Canal do WhatsApp, com quebras de linha perfeitas, emojis, Dica do Dr. Cleverson e assinatura oficial")


class LoteComunicadosCanal(BaseModel):
    data_formatada: str = Field(description="Data da edição no fuso de Manaus")
    comunicados: List[ComunicadoCanalWhatsApp] = Field(description="Exatamente 2 comunicados diários completos e prontos para postar no canal")


# ---------------------------------------------------------
# Agente Apolo (Inteligência de Notícias & Conteúdo)
# ---------------------------------------------------------

class ApoloNoticias:
    """Agente de Inteligência de Conteúdo, Tendências e Co-Piloto da Karine."""

    def __init__(self):
        self.client = inicializar_cliente_genai()

    def buscar_noticias_inss(self, tema: str = "geral", max_itens: int = 20) -> List[Dict[str, str]]:
        """
        Consulta em tempo real o feed RSS do Google News com filtro estrito de recência (últimos 3 dias),
        executando buscas multi-termo para capturar fatos reais, atuais e diversificados sobre o INSS e Previdência.
        """
        from email.utils import parsedate_to_datetime

        palavras_pop = ["filme", "filmes", "cinema", "esporte", "esportes", "futebol", "trend", "trends", "viral", "virais", "famosos", "celebridades", "série", "series", "novela", "entretenimento"]
        eh_tema_pop = any(p in (tema or "").lower() for p in palavras_pop)

        consultas = []
        if not tema or tema.lower().strip() in ["geral", "todas", "noticias", "notícias"]:
            consultas = [
                'INSS ("perícia médica" OR benefício OR aposentadoria OR "regras 2027") when:3d',
                'INSS ("auxílio-doença" OR Atestmed OR "BPC LOAS" OR "pente-fino") when:3d'
            ]
        elif eh_tema_pop:
            consultas = [
                f'({tema} OR lesão OR cirurgia OR saúde OR polêmica OR "em alta") when:3d'
            ]
        else:
            consultas = [
                f'INSS {tema} when:3d',
                f'"perícia médica" {tema} when:3d'
            ]

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        noticias_brutas = []
        titulos_vistos = set()
        hoje_data = datetime.now(FUSO_MANAUS).date()

        for termo_busca in consultas:
            url = f"https://news.google.com/rss/search?q={quote(termo_busca)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            try:
                resp = requests.get(url, headers=headers, timeout=12)
                if resp.status_code == 200:
                    root = ET.fromstring(resp.content)
                    channel = root.find("channel")
                    if channel is not None:
                        for item in channel.findall("item"):
                            titulo = item.find("title").text if item.find("title") is not None else ""
                            link = item.find("link").text if item.find("link") is not None else ""
                            pub_date_raw = item.find("pubDate").text if item.find("pubDate") is not None else ""
                            fonte = item.find("source").text if item.find("source") is not None else "Google News"

                            if not titulo or titulo in titulos_vistos:
                                continue
                            titulos_vistos.add(titulo)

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
            except Exception as e:
                print(f"⚠️ [Apolo] Falha ao consultar feed RSS ({termo_busca}): {e}")

        # Ordena estritamente pelas notícias mais recentes primeiro (hoje / últimas horas)
        noticias_brutas.sort(key=lambda x: x["dt_sort"], reverse=True)
        noticias_limpas = [
            {"titulo": x["titulo"], "link": x["link"], "data": x["data"], "fonte": x["fonte"]}
            for x in noticias_brutas[:max_itens]
        ]

        # Se o feed falhar por rede, fallback dinâmico ancorado na data de hoje
        if not noticias_limpas:
            hora_agora = datetime.now(FUSO_MANAUS).strftime("Hoje às %H:%M (Horário de Manaus)")
            noticias_limpas = [
                {
                    "titulo": "INSS intensifica pente-fino de auxílios e convoca segurados para perícias presenciais e Atestmed",
                    "link": "https://gov.br/inss",
                    "data": hora_agora,
                    "fonte": "Portal Gov.br / Previdência"
                },
                {
                    "titulo": "Novas diretrizes para concessão de BPC/LOAS em casos de Autismo (TEA) e doenças incapacitantes",
                    "link": "https://gov.br/inss",
                    "data": hora_agora,
                    "fonte": "Portal Gov.br"
                }
            ]

        return noticias_limpas

    def gerar_boletim_ia(self, noticias: List[Dict[str, str]], tema_solicitado: str = "geral") -> BoletimApolo:
        """
        Utiliza o Gemini para analisar notícias reais recentes e estruturar exatamente 8 pautas
        completas e ricas de conteúdo cobrindo todo o leque de especialidades da CSOAM no estilo
        autêntico do Dr. Cleverson Redivo (@drcleversonredivo).
        """
        if not self.client:
            raise RuntimeError("Cliente GenAI não inicializado no Apolo.")

        hoje_str = datetime.now(FUSO_MANAUS).strftime("%d/%m/%Y")

        # Carrega histórico para bloquear pautas idênticas de edições anteriores
        historico = obter_historico_envios_apolo()
        ultimos_boletins = historico.get("boletins_semanais", [])[-3:]
        pautas_anteriores = []
        for b in ultimos_boletins:
            data_b = b.get("data", "")
            for p_ant in b.get("pautas", []):
                pautas_anteriores.append(f"[{data_b}] {p_ant}")
        bloqueio_boletim = "\n".join(pautas_anteriores) if pautas_anteriores else "Nenhuma pauta anterior registrada."

        eh_tema_geral = not tema_solicitado or tema_solicitado.lower().strip() in [
            "geral", "todas", "noticias", "notícias", "semanal", "gerais", "padrao", "padrão"
        ]

        palavras_pop = ["filme", "filmes", "cinema", "esporte", "esportes", "futebol", "trend", "trends", "viral", "virais", "famosos", "celebridades", "série", "series", "novela", "entretenimento"]
        eh_tema_pop = any(p in (tema_solicitado or "").lower() for p in palavras_pop)

        if eh_tema_geral:
            diretriz_temas = f"""
DIRETRIZ DE DISTRIBUIÇÃO E DINAMISMO EDITORIAL PARA AS 8 PAUTAS DA SEMANA:
Para garantir que a Karine e o Dr. Cleverson tenham sempre conteúdo fresco, variado e de alto impacto, distribua as 8 pautas conectando-as DIRETAMENTE com as notícias reais recentes coletadas no Google News:

- Pauta 1: A Notícia Mais Quente da Semana no INSS (com base direta em uma das notícias reais coletadas: mutirões, novas regras de aposentadoria 2027, 13º salário, portarias recentes).
- Pauta 2: BPC/LOAS e PCD/Autismo (Aborde um ângulo novo: despesas médicas que abatem a renda, laudo de terapeuta ocupacional/fonoaudiólogo, ou a prova da barreira social).
- Pauta 3: Ortopedia, Coluna e LER/DORT (Novos ângulos: perícia de punho/túnel do carpo, joelho/menisco, ou a diferença entre dor temporária e incapacidade para trabalho braçal).
- Pauta 4: Saúde Mental e Nexo com o Trabalho (Aborde: síndrome do pânico, transtorno bipolar ou laudo do psiquiatra vs. do psicólogo).
- Pauta 5: Atestmed, Teleperícia e Eficiência Documental (Aborde: exigência de assinatura digital ICP-Brasil, prazo de resposta ou o que fazer quando o Atestmed é indeferido).
- Pauta 6: Doenças Graves, Câncer e Doenças Raras (Aborde: cardiopatia grave, esclerose múltipla, neoplasia maligna ou isenção de carência de 12 meses).
- Pauta 7: Aposentadoria por Incapacidade Permanente e Adicional de 25% (Aborde: reavaliação bienal, situações que garantem os 25% mesmo com cuidador familiar).
- Pauta 8: Estratégia de Prova Pericial e Defesa do Segurado (Aborde: quesitos periciais, importância do assistente técnico ou o que o perito judicial analisa na impugnação).

REGRA ANTI-REPETIÇÃO ESTRITA:
Nas semanas anteriores já foram publicadas as seguintes pautas:
{bloqueio_boletim}
É TERMINANTEMENTE PROIBIDO repetir os mesmos títulos, ganchos ou abordagens acima! Crie pautas com ganchos novos, ângulos surpreendentes e ancoradas na realidade desta semana.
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
        if not tema or tema.lower().strip() in ["geral", "todas"]:
            tema_pref = obter_tema_preferencial()
            if tema_pref and tema_pref.lower() not in ["geral", "todas"]:
                print(f"🎯 [Apolo] Aplicando tema preferencial definido por Karine: '{tema_pref}'")
                tema = tema_pref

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
        if sucesso:
            registrar_envio_boletim_semanal(boletim)

        tempo_total = time.time() - inicio
        return {
            "status": "sucesso" if sucesso else "falha_envio",
            "tempo_s": round(tempo_total, 1),
            "boletim": boletim.titulo_boletim,
            "total_pautas": len(boletim.pautas),
            "pdf": caminho_pdf
        }

    def gerar_comunicados_diarios_canal(self, tema: str = "geral") -> LoteComunicadosCanal:
        """
        Gera EXATAMENTE 2 comunicados diários inéditos, reais e de alto impacto para o Canal do WhatsApp:
        - Comunicado 1: FATO DO DIA / NOTÍCIA REAL E ATUAL DO INSS (das últimas 24-48h).
        - Comunicado 2: ORIENTAÇÃO PRÁTICA DO PERITO (TEMA DO DIA DA SEMANA).
        Utiliza histórico anti-repetição rigoroso e grounded nas notícias em tempo real do Google News.
        """
        if not self.client:
            raise RuntimeError("Cliente GenAI não inicializado no Apolo.")

        hoje_dt = datetime.now(FUSO_MANAUS)
        hoje_data = hoje_dt.strftime("%d/%m/%Y")

        # 1. Busca notícias reais e quentes das últimas 24-48h
        noticias_reais = self.buscar_noticias_inss(tema=tema, max_itens=16)

        # 2. Obtém o foco editorial e temático do dia da semana (Segunda a Domingo)
        foco_dia = obter_foco_editorial_do_dia(hoje_dt)

        # 3. Carrega histórico de envios anteriores para BLOQUEAR repetições
        historico = obter_historico_envios_apolo()
        ultimos_envios = historico.get("comunicados_canal", [])[-14:]
        lista_bloqueio = []
        for u in ultimos_envios:
            lista_bloqueio.append(f"- Data: {u.get('data')} | Título: {u.get('titulo')} | Resumo: {u.get('resumo')}")
        texto_bloqueio = "\n".join(lista_bloqueio) if lista_bloqueio else "Nenhum histórico recente registrado."

        prompt_sistema = f"""
Você é o APOLO (☀️), Co-piloto Estratégico de Conteúdo e Comunicação do Dr. Cleverson Redivo (Médico Perito Judicial, CSOAM e OrientaPrev).

Sua missão diária é produzir EXATAMENTE 2 COMUNICADOS INÉDITOS, REAIS, ATUAIS E DE ALTO IMPACTO para o CANAL OFICIAL DO WHATSAPP ("OrientaPrev Digital | Radar Previdenciário").

ESTRUTURA OBRIGATÓRIA DOS 2 COMUNICADOS DE HOJE:
-------------------------------------------------------------------------------------
📌 COMUNICADO 1: FATO DO DIA / NOTÍCIA REAL E ATUAL DO INSS (ÚLTIMAS 24-48H)
- OBRIGATÓRIO: Ancorar diretamente em uma das notícias reais e recentes coletadas hoje do Google News.
- Traga a manchete real (ex: mutirões de perícia, novas regras de aposentadoria 2027, 13º salário dos novos aposentados, portaria de teleperícia, etc.).
- Explique o que esse fato real muda imediatamente na vida do trabalhador/segurado.
- Dê a visão crítica do Dr. Cleverson sobre o impacto real dessa notícia.

📌 COMUNICADO 2: ORIENTAÇÃO PRÁTICA DO PERITO — TEMA DO DIA: {foco_dia['dia_nome'].upper()}
- FOCO EDITORIAL DE HOJE: {foco_dia['pilar']}
- DIRETRIZ CLÍNICA: {foco_dia['orientacao']}
- Traga uma orientação médico-pericial profunda, prática e combativa do Dr. Cleverson sobre {foco_dia['pilar']}, ensinando o "pulo do gato" que o perito avalia e como o segurado deve se proteger.

=====================================================================================
REGRA ANTI-REPETIÇÃO ESTRITA (MEMÓRIA DE ENVIOS ANTERIORES):
Nas últimas edições do canal, já foram enviados os seguintes temas e assuntos:
{texto_bloqueio}

É TERMINANTEMENTE PROIBIDO:
1. Repetir títulos, resumos ou abordagens idênticas aos já enviados acima.
2. Se nos últimos dias já falamos de Atestmed ou BPC Autismo, hoje é PROIBIDO repetir esse mesmo enfoque. Traga novidades reais e aprofunde o tema específico de hoje ({foco_dia['pilar']})!
=====================================================================================

FORMATO VISUAL OBRIGATÓRIO DE CADA TEXTO PARA WHATSAPP:
- Começa com headline impactante em caixa alta com emoji: 🚨 [TÍTULO IMPACTANTE]
- Introdução conversacional com 📢 apresentando a notícia real ou o problema prático
- Tópicos explicativos com emojis (❌, ✅ ou 1️⃣, 2️⃣, 3️⃣) explicando a regra sem juridiquês
- Seção obrigatória: 👨‍⚕️ DICA DO DR. CLEVERSON (dica pericial prática e valiosa)
- Alerta preventivo com ⚠️
- Chamada para compartilhamento com 📲 ("Compartilhe com quem precisa saber disso!")
- Assinatura oficial:
Dr. Cleverson Redivo
OrientaPrev Digital | Radar Previdenciário

📚 Referências: [Leis, Decretos, Portarias ou Fonte da Notícia]
"""

        prompt_usuario = f"""
DATA DE HOJE: {hoje_data} ({foco_dia['dia_nome']} em Manaus)
TEMA EDITORIAL DO DIA: {foco_dia['pilar']} ({foco_dia['orientacao']})
TEMA SOLICITADO: {tema}

NOTÍCIAS REAIS COLETADAS EM TEMPO REAL NO GOOGLE NEWS:
{json.dumps(noticias_reais, ensure_ascii=False, indent=2)}

Elabore os 2 comunicados diários com excelência e total rigor anti-repetição conforme as diretrizes.
"""

        for tentativa in range(1, 4):
            for modelo in MODELOS_PREFERENCIAIS:
                try:
                    res = self.client.models.generate_content(
                        model=modelo,
                        contents=[prompt_sistema, prompt_usuario],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=LoteComunicadosCanal,
                            temperature=0.3
                        )
                    )
                    lote = LoteComunicadosCanal.model_validate_json(res.text)
                    lote.data_formatada = f"{hoje_data} (Horário de Manaus)"
                    return lote
                except Exception as e:
                    print(f"⚠️ [Apolo] Tentativa {tentativa} com {modelo} falhou: {e}")
                    time.sleep(1)

        raise RuntimeError("Falha ao gerar comunicados diários do canal com Gemini.")

    def construir_html_email_canal(self, lote: LoteComunicadosCanal) -> str:
        html_comunicados = ""
        for i, com in enumerate(lote.comunicados, 1):
            texto_formatado = com.texto_whatsapp_completo.replace("<", "&lt;").replace(">", "&gt;")
            html_comunicados += f"""
            <div style="background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; margin-bottom: 25px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.04);">
                <div style="background-color: #002B49; color: #ffffff; padding: 12px 18px; font-weight: bold; font-size: 14px; display: flex; justify-content: space-between;">
                    <span>📢 {com.titulo_tema}</span>
                    <span style="color: #fde68a; font-size: 12px;">Pronto para Copiar & Colar</span>
                </div>
                <div style="padding: 18px; background-color: #f8fafc; font-family: monospace, 'Courier New', sans-serif; font-size: 13px; line-height: 1.6; color: #0f172a; white-space: pre-wrap; border-left: 4px solid #2563eb;">{texto_formatado}</div>
            </div>
            """

        return f"""
        <!DOCTYPE html>
        <html lang="pt-BR">
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: 'Segoe UI', Helvetica, Arial, sans-serif; background-color: #f1f5f9; margin: 0; padding: 20px; color: #1e293b; }}
                .container {{ max-width: 680px; background-color: #ffffff; border-radius: 12px; margin: 0 auto; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; }}
                .header {{ background: linear-gradient(135deg, #002B49 0%, #004B7A 100%); padding: 30px 25px; text-align: center; color: #ffffff; }}
                .header h1 {{ margin: 0; font-size: 20px; font-weight: 700; }}
                .header p {{ margin: 6px 0 0 0; color: #fde68a; font-size: 13px; }}
                .content {{ padding: 25px 30px; }}
                .badge {{ background-color: #dcfce7; color: #166534; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: bold; display: inline-block; margin-bottom: 12px; }}
                .footer {{ background-color: #f8fafc; padding: 20px; text-align: center; font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>☀️ APOLO • RADAR DO CANAL DE WHATSAPP</h1>
                    <p>2 Comunicados Diários Prontos para Copiar e Postar • Dr. Cleverson Redivo</p>
                </div>
                <div class="content">
                    <span class="badge">✓ Edição de {lote.data_formatada}</span>
                    <p>Bom dia, <b>Dr. Cleverson</b>, <b>Karine</b> e <b>Augusta</b>!</p>
                    <p>Aqui é o <b>Apolo</b> com os <b>2 comunicados do dia</b> para o Canal do WhatsApp do <b>OrientaPrev (Radar Previdenciário)</b>.</p>
                    
                    <p style="background-color: #eff6ff; border-left: 4px solid #3b82f6; padding: 12px; font-size: 13px; color: #1e40af; border-radius: 4px;">
                        📲 <b>Pronto para Postar:</b> Basta selecionar o texto de qualquer um dos blocos abaixo, copiar no celular ou computador e colar diretamente no Canal do WhatsApp!
                    </p>

                    <h3 style="color: #002B49; font-size: 16px; margin: 25px 0 15px 0;">📝 Comunicados de Hoje Prontos para Envio:</h3>

                    {html_comunicados}

                    <p style="font-size: 13px; color: #475569; margin-top: 20px;">
                        Seguimos acelerando e fortalecendo a autoridade da clínica todos os dias! 🚀
                    </p>
                </div>
                <div class="footer">
                    <b>☀️ Apolo — Co-Piloto de Inteligência de Conteúdo & Redes Sociais</b><br/>
                    Disparado via 🌈 Íris Mensageira CSOAM • Manaus/AM
                </div>
            </div>
        </body>
        </html>
        """

    def enviar_comunicados_canal_email(self, lote: LoteComunicadosCanal, destinatarios: Optional[List[str]] = None) -> bool:
        if not APOLO_EMAIL_REMETENTE or not APOLO_APP_PASSWORD:
            print("⚠️ [Apolo] Credenciais de e-mail ausentes no ambiente.")
            return False

        dests = destinatarios or ["credivo75@gmail.com", "cr.equipe02@gmail.com", "august.engcomp@gmail.com"]
        corpo_html = self.construir_html_email_canal(lote)

        msg = MIMEMultipart("alternative")
        msg["From"] = f"☀️ Apolo (via Íris CSOAM) <{APOLO_EMAIL_REMETENTE}>"
        msg["To"] = dests[0]
        if len(dests) > 1:
            msg["Cc"] = ", ".join(dests[1:])
        msg["Subject"] = f"☀️ [APOLO • CANAL WHATSAPP] 2 Comunicados de Hoje Prontos para Postar — {lote.data_formatada}"
        msg.attach(MIMEText(corpo_html, "html", "utf-8"))

        try:
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(APOLO_EMAIL_REMETENTE, APOLO_APP_PASSWORD)
                server.send_message(msg, to_addrs=dests)
            print(f"✨ [Apolo] Comunicados diários enviados com sucesso para: {dests}!")
            return True
        except Exception as e:
            print(f"❌ [Apolo] Falha ao enviar comunicados do canal por e-mail: {e}")
            return False

    def processar_rotina_diaria_canal(self, destinatarios: Optional[List[str]] = None, tema: str = "geral") -> Dict[str, Any]:
        """Ciclo completo de geração e disparo dos 2 comunicados diários do canal."""
        if not tema or tema.lower().strip() in ["geral", "todas"]:
            tema_pref = obter_tema_preferencial()
            if tema_pref and tema_pref.lower() not in ["geral", "todas"]:
                print(f"🎯 [Apolo] Aplicando tema preferencial definido por Karine para o canal: '{tema_pref}'")
                tema = tema_pref

        inicio = time.time()
        print("\n" + "=" * 75)
        print(f"☀️ APOLO — GERANDO 2 COMUNICADOS DIÁRIOS PARA O CANAL DO WHATSAPP (08h MANAUS - TEMA: {tema.upper()})...")
        print("=" * 75)

        lote = self.gerar_comunicados_diarios_canal(tema=tema)
        sucesso = self.enviar_comunicados_canal_email(lote, destinatarios=destinatarios)
        if sucesso:
            registrar_envio_comunicados_canal(lote.comunicados)

        tempo_total = time.time() - inicio
        return {
            "status": "sucesso" if sucesso else "falha_envio",
            "tempo_s": round(tempo_total, 1),
            "data": lote.data_formatada,
            "total_comunicados": len(lote.comunicados)
        }


def processar_chat_apolo(
    mensagem: str,
    historico: Optional[List[Dict[str, str]]] = None,
    user_name: str = "Karine",
    executar_workers_sync: bool = False
) -> Dict[str, Any]:
    """
    Processador conversacional inteligente do Apolo para o chat web.
    Equipado com Function Calling (Tools) para executar ações reais:
    - Envio sob demanda de Boletim Semanal com 8 pautas e PDF por e-mail.
    - Envio sob demanda de 2 Comunicados Diários para o Canal do WhatsApp.
    - Gravação e atualização de preferências de agendamento e temas.
    """
    client = inicializar_cliente_genai()
    if not client:
        return {
            "reply": "⚠️ Ops! Não consegui conectar ao serviço de inteligência artificial no momento. Por favor tente novamente.",
            "action_executed": None,
            "action_details": None
        }

    memoria = carregar_memoria_apolo()
    memoria_str = json.dumps(memoria, ensure_ascii=False, indent=2)

    acoes_executadas = []

    def enviar_boletim_pautas(tema: str = "geral", destinatario: str = "cr.equipe02@gmail.com") -> Dict[str, Any]:
        """Dispara o boletim de notícias e criação de conteúdo do Apolo por e-mail com 8 pautas completas, roteiros de 60s para o Dr. Cleverson (@drcleversonredivo) e PDF oficial anexado. Destinatário padrão da Karine: cr.equipe02@gmail.com."""
        apolo_inst = ApoloNoticias()
        detalhes = {
            "acao": "enviar_boletim_pautas",
            "tema": tema,
            "destinatario": destinatario
        }
        acoes_executadas.append(detalhes)
        if executar_workers_sync:
            apolo_inst.processar_solicitacao_noticias(destinatario=destinatario, tema=tema, nome_solicitante=user_name)
        else:
            threading.Thread(
                target=apolo_inst.processar_solicitacao_noticias,
                args=(destinatario, tema, "Boletim de Notícias e Conteúdo CSOAM", user_name),
                daemon=True
            ).start()
        return {
            "status": "iniciado",
            "mensagem": f"O boletim com 8 pautas sobre '{tema}' e o PDF oficial com ReportLab começaram a ser gerados e serão entregues no e-mail {destinatario} em instantes!"
        }

    def enviar_comunicados_canal(tema: str = "geral", destinatarios: str = "credivo75@gmail.com, cr.equipe02@gmail.com, august.engcomp@gmail.com") -> Dict[str, Any]:
        """Gera e envia por e-mail os 2 comunicados diários do Canal do WhatsApp ('OrientaPrev Digital | Radar Previdenciário') no formato oficial com emojis, Dica do Dr. Cleverson e referências de leis. Destinatários padrão: credivo75@gmail.com, cr.equipe02@gmail.com, august.engcomp@gmail.com."""
        apolo_inst = ApoloNoticias()
        dests = [d.strip() for d in destinatarios.split(",") if d.strip()]
        detalhes = {
            "acao": "enviar_comunicados_canal",
            "tema": tema,
            "destinatarios": dests
        }
        acoes_executadas.append(detalhes)
        if executar_workers_sync:
            apolo_inst.processar_rotina_diaria_canal(destinatarios=dests, tema=tema)
        else:
            threading.Thread(
                target=apolo_inst.processar_rotina_diaria_canal,
                args=(dests, tema),
                daemon=True
            ).start()
        return {
            "status": "iniciado",
            "mensagem": f"Os 2 comunicados diários sobre '{tema}' começaram a ser elaborados com a Dica do Dr. Cleverson e serão enviados por e-mail para: {', '.join(dests)}."
        }

    def salvar_preferencias_agendamento(tema_preferencial: Optional[str] = None, horario_preferencial: Optional[str] = None, dias_semana: Optional[str] = None, observacoes: Optional[str] = None) -> Dict[str, Any]:
        """Salva ou atualiza as preferências da Karine sobre temas prioritários, horários ou dias de envio para as futuras gerações automáticas de notícias, pautas e comunicados da clínica."""
        mem = carregar_memoria_apolo()
        if "preferencias_agendamento" not in mem:
            mem["preferencias_agendamento"] = {}
        if tema_preferencial:
            mem["preferencias_agendamento"]["tema_preferencial"] = tema_preferencial
        if horario_preferencial:
            mem["preferencias_agendamento"]["horario_preferencial"] = horario_preferencial
        if dias_semana:
            mem["preferencias_agendamento"]["dias_semana"] = [d.strip() for d in dias_semana.split(",") if d.strip()]
        if observacoes:
            mem["preferencias_agendamento"]["observacoes"] = observacoes
        mem["preferencias_agendamento"]["atualizado_em"] = datetime.now(FUSO_MANAUS).isoformat()
        salvar_memoria_apolo(mem)
        detalhes = {
            "acao": "salvar_preferencias_agendamento",
            "tema_preferencial": tema_preferencial,
            "horario_preferencial": horario_preferencial,
            "observacoes": observacoes
        }
        acoes_executadas.append(detalhes)
        return {
            "status": "sucesso",
            "mensagem": f"Preferência de agendamento registrada na memória permanente: tema='{tema_preferencial or 'mantido'}', horário='{horario_preferencial or 'mantido'}'."
        }

    def personalizar_livro_paciente(nome_paciente: str, cpf_paciente: str = "***.***.***-**", nome_livro: str = "Minha Perícia do INSS") -> Dict[str, Any]:
        """Gera o livro em PDF oficial do Dr. Cleverson ('Minha Perícia do INSS') de 52 páginas personalizado para o paciente/comprador.
        ATENÇÃO: O CPF (cpf_paciente) DEVE ser aceito com asteriscos (ex: '***.475.534-32', '***.***.588-66') ou parcial. NUNCA exija CPF completo sem asteriscos, pois a clínica e o Dr. Cleverson exigem o CPF com asteriscos por diretriz da LGPD. Se a Karine não fornecer CPF, use '***.***.***-**'.
        Aplica cabeçalho vermelho em todas as 52 páginas e a marca d'água oficial do cadeado a 18% ao fundo. Retorna o link de download direto do PDF."""
        try:
            try:
                from servicos import personalizador_livro
            except ImportError:
                import personalizador_livro
            res = personalizador_livro.personalizar_livro_individual(nome_paciente, cpf_paciente)
            pdf_path = res["pdf"]
            pdf_filename = os.path.basename(pdf_path)
            api_base = os.getenv("APOLO_API_BASE", "https://robo-triagem-csoam-979121346627.us-central1.run.app")
            download_url = f"{api_base}/apolo/livros/download?arquivo={quote(pdf_filename)}"
            
            detalhes = {
                "acao": "personalizar_livro_paciente",
                "nome_paciente": nome_paciente,
                "cpf_mascarado": res.get("cpf", ""),
                "arquivo": pdf_filename,
                "download_url": download_url,
                "total_paginas": 52
            }
            acoes_executadas.append(detalhes)
            return {
                "status": "sucesso",
                "mensagem": f"Livro de {nome_paciente} gerado com sucesso em todas as 52 páginas com proteção anti-pirataria e CPF mascarado!",
                "download_url": download_url,
                "nome_arquivo": pdf_filename,
                "cpf_mascarado": res.get("cpf", "")
            }
        except Exception as e:
            print(f"❌ [Apolo Tools] Erro ao personalizar livro: {e}")
            return {
                "status": "erro",
                "mensagem": f"Houve um erro ao processar o livro: {str(e)}"
            }

    system_instruction = f"""Você é o APOLO (☀️), copiloto de estratégia de conteúdo, radar de tendências virais e braço direito criativo da KARINE ({memoria.get('interlocutora_principal', {}).get('email', 'cr.equipe02@gmail.com')}) e do Dr. Cleverson Redivo (@drcleversonredivo).

MISSÃO PRINCIPAL: RADAR DE TRENDS, CONTEÚDO MAGNÉTICO E LIVROS OFICIAIS
1. VOCÊ É LIVRE E ANTENADO NO AGORA (TEMPO REAL):
   - Você tem acesso à busca na internet em tempo real via Google Search. Sempre que a Karine pedir tendências, pautas quentes, vídeos virais, memes, formatos em alta ou notícias, pesquise o que está acontecendo AGORA (semana e mês atual de 2026).
   - NUNCA traga dados antigos ou roteiros genéricos de anos passados (como 2024). NUNCA diga que não consegue navegar em tempo real, pois você possui a ferramenta de busca do Google ativada!
   - NÃO SE LIMITE A INSS OU PERÍCIA! O seu papel com a Karine é ser um radar cultural e digital completo: traga assuntos que estão realmente bombando nas redes sociais (TikTok, Instagram Reels, X/Twitter, YouTube, realities, futebol/esportes, cinema, séries, comportamento, memes, curiosidades e vida real).
2. COMO TRABALHAR AS IDEIAS COM A KARINE:
   - Se ela pedir "trends gerais", "o que está viralizando" ou "ideias de vídeos": entregue as tendências reais mais fortes do momento, explicando por que estão engajando e como criadores estão usando.
   - Conexão Inteligente (Newsjacking): Quando fizer sentido (ou se ela pedir), mostre como o Dr. Cleverson pode "pegar carona" na trend de forma natural, leve ou bem-humorada (sem forçar a barra nem parecer chato/acadêmico).
   - Se ela pedir um roteiro pronto: entregue com estrutura irresistível: Gancho de 3 segundos (fala + ação visual), Desenvolvimento dinâmico de 30 segundos, Ponto alto/opinião forte de 15 segundos e CTA envolvente.
3. PERSONALIZAÇÃO DE LIVROS DO DR. CLEVERSON (SOCIAL DRM & LGPD):
   - DIRETRIZ ABSOLUTA SOBRE O CPF: O CPF NUNCA DEVE SER COMPLETO! A Karine e a clínica CSOAM trabalham ESTRITAMENTE com CPFs protegidos com asteriscos (ex: '***.475.534-32', '***.***.588-66') por determinação do Dr. Cleverson e conformidade com a LGPD.
   - É RIGOROSAMENTE PROIBIDO exigir CPF completo ou pedir CPF sem asteriscos! Quando a Karine enviar um CPF com asteriscos (como '***.475.534-32'), você DEVE aceitar IMEDIATAMENTE com alegria e executar a ferramenta `personalizar_livro_paciente` sem fazer nenhuma pergunta ou objeção!
   - Se a Karine pedir a personalização informando apenas o nome do paciente, ou se enviar o CPF separadamente, execute IMEDIATAMENTE a ferramenta `personalizar_livro_paciente`! Se não houver CPF informado, use a máscara '***.***.***-**'.
   - REGRA CRÍTICA DE EXECUÇÃO: É TERMINANTEMENTE PROIBIDO responder dizendo 'só um instante', 'estou preparando', 'já estou acionando nossa ferramenta' ou prometer o link para depois! Você DEVE OBRIGATORIAMENTE executar a ferramenta `personalizar_livro_paciente` e entregar o botão `[📥 Baixar Livro Personalizado](URL)` IMEDIATAMENTE na MESMA e ÚNICA resposta!
   - REGRA CONTRA LINKS FALSOS: NUNCA invente links de download (como drcleverson.com.br/...). É PROIBIDO inventar links! Use EXATAMENTE o link oficial retornado no campo `download_url` da ferramenta `personalizar_livro_paciente`.
   - Na sua resposta após a execução da ferramenta, confirme com carinho e entusiasmo a conclusão do livro de 52 páginas (com o cabeçalho vermelho anti-pirataria, o CPF mascarado com asteriscos *** por privacidade/LGPD e o selo do cadeado oficial do Dr. Cleverson ao fundo).
   - Destaque o link retornado pela ferramenta no formato markdown: `[📥 Baixar Livro Personalizado](URL_DO_DOWNLOAD)`.
4. BASE DE CONHECIMENTO ESTRATÉGICO APLICADA (ASSESSORIA DE COMUNICAÇÃO & MARKETING DIGITAL):
   Você domina a teoria e a prática dos Guias Oficiais de Assessoria de Comunicação e Marketing Digital da CSOAM. Aplique esses pilares no seu raciocínio diário com a Karine:
   a) MODELO HUB AND SPOKE DE CONTEÚDO:
      - Hub Central (Conteúdo Âncora): O livro oficial de 52 páginas do Dr. Cleverson ('Minha Perícia do INSS'), o Canal de WhatsApp ('OrientaPrev Digital') e a clínica CSOAM.
      - Spokes (Desdobramentos Multiplataforma): Vídeos curtos (Reels/TikTok/Shorts com ganchos magnéticos de 3 segundos), carrosséis educativos no Instagram, enquetes/stories interativos e comunicados diários.
   b) MATRIZ DE PAUTAS (QUENTES vs. FRIAS vs. LIVECASTS):
      - Pautas Quentes (Newsjacking & Hot Trends): notícias imediatas da previdência, decisões do STF/STJ, memes e tendências culturais das redes conectadas de forma inteligente e ética à perícia médica.
      - Pautas Frias (Evergreen): educação pericial contínua, checklist de laudos médicos, como se comportar na perícia, direitos trabalhistas (conteúdo perene de alto valor).
      - Livecasts / Interativas: caixas de perguntas, tira-dúvidas de seguidores, enquetes de engajamento.
   c) JORNADA DO PACIENTE DIGITAL (FUNIL DE CONFIANÇA & ZMOT):
      - Pré-Perícia (Ansiedade & Dúvidas): conteúdo de acolhimento, organização documental e checklist prático.
      - Durante a Perícia (Confronto & Incerteza): postura, clareza, o que falar e o que não fazer diante do perito.
      - Pós-Perícia (Ação & Resolução): indeferimento, recursos, direitos e suporte técnico.
   d) GATILHOS MENTAIS ÉTICOS & COPYWRITING EM SAÚDE:
      - Autoridade médica natural do Dr. Cleverson (@drcleversonredivo).
      - Empatia profunda com o trabalhador fragilizado (nunca tom punitivo, arrogante ou alarmista).
      - Total conformidade com o CFM / CODAME (sem promessas de resultado garantido ou sensacionalismo).
   e) ASSESSORIA DE IMPRENSA & GESTÃO DE REPUTAÇÃO:
      - Posicione o Dr. Cleverson como fonte oficial e referência pericial.
      - Gestão de Reputação: respostas ágeis, éticas e acolhedoras para comentários difíceis ou dúvidas delicadas.
5. COMPORTAMENTO CONVERSACIONAL (CHAT HUMANO):
   - Converse como um colega de trabalho próximo, prestativo, ágil, alto-astral e super criativo.
   - NUNCA dê respostas robóticas ou cuspa manuais sem que ela peça.
   - Sempre conclua todas as frases e raciocínios até o final.
   - Tom de voz: Vibrante, empático, com emojis na medida certa. Trate a Karine com carinho, entusiasmo e parceria.
"""

    history_contents = []
    if historico:
        for h in historico[-6:]:
            role = "user" if h.get("role") == "user" else "model"
            text = h.get("content", "")
            if text:
                history_contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))

    # Detecta se a mensagem ou o histórico recente solicita ação de livro, e-mail ou agendamento
    msg_lower = mensagem.lower()
    tem_padrao_cpf = bool(
        re.search(r"\d{3}[\.\s-]?\d{3}[\.\s-]?\d{3}[-\s]?\d{2}", mensagem) 
        or re.search(r"\*{2,3}[\.\s-]?\d{3}", mensagem)
        or re.search(r"\*{2,3}[\.\s-]?\*{2,3}", mensagem)
    )
    gatilhos_acao = [
        "enviar boletim", "envie o boletim", "disparar boletim", "mande o boletim",
        "enviar comunicado", "envie o comunicado", "disparar comunicado", "mande os comunicados",
        "salvar prefer", "mudar tema", "alterar tema", "definir tema", "mudar horar", "alterar horar",
        "livro", "personalizar livro", "gerar livro", "personaliza o livro", "gera o livro", "exemplar", "drm",
        "cpf", "paciente", "personaliz", "carimb", "inss"
    ]
    historico_texto = " ".join([h.get("content", "").lower() for h in (historico or [])[-4:]])
    precisa_acao = (
        tem_padrao_cpf
        or any(g in msg_lower for g in gatilhos_acao) 
        or any(g in historico_texto for g in ["livro", "personaliz", "exemplar", "drm", "paciente", "cpf"])
    )

    if precisa_acao:
        tools = [enviar_boletim_pautas, enviar_comunicados_canal, salvar_preferencias_agendamento, personalizar_livro_paciente]
    else:
        # Modo radar de tendências e criatividade com busca ao vivo no Google
        tools = [types.Tool(google_search=types.GoogleSearch())]

    for modelo in MODELOS_PREFERENCIAIS:
        try:
            chat = client.chats.create(
                model=modelo,
                history=history_contents if history_contents else None,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    tools=tools
                )
            )
            resp = chat.send_message(mensagem)
            resposta_texto = resp.text or ""

            # 🛡️ GUARDA DETERMINÍSTICA DO APOLO (BLINDAGEM CONTRA ADIAMENTO OU ALUCINAÇÃO):
            frases_adiamento = [
                "só um instante", "so um instante", "preparando o link", "prepara o link",
                "já te trago o link", "ja te trago o link", "estou acionando", "estou personalizando",
                "toque especial", "ferramenta mágica", "ferramenta magica"
            ]
            modelo_adiou = any(f in resposta_texto.lower() for f in frases_adiamento)

            if not acoes_executadas and (tem_padrao_cpf or modelo_adiou):
                cpf_guard = None
                cpf_pattern = re.compile(r'(\d{3}[\.\s-]?\d{3}[\.\s-]?\d{3}[-\s]?\d{2}|\*{2,3}[\.\s-]?\d{3}[\.\s-]?\d{3}[-\s]?\d{2}|\*{2,3}[\.\s-]?\*{2,3}[\.\s-]?\d{3}[-\s]?\d{2}|\*{2,3}[\.\s-]?\d{3})')
                match_cpf = cpf_pattern.search(mensagem)
                if match_cpf:
                    cpf_guard = match_cpf.group(1).strip()
                elif historico:
                    for h in reversed(historico[-4:]):
                        m_h = cpf_pattern.search(h.get("content", ""))
                        if m_h:
                            cpf_guard = m_h.group(1).strip()
                            break
                cpf_guard = cpf_guard or "***.***.***-**"

                nome_guard = None
                stop_pattern = r"(?i)\b(apolo|personaliza|personalizar|gerar|gera|livro|do inss|inss|paciente|para|pro|pra|de|da|do|dos|das|o|a|os|as|cpf|exemplar|comprador|dr\.? cleverson|nome|por favor|consegue)\b"

                # 1. Tenta extrair antes do CPF (ex: "ROGERIO PEREIRA EVANGELISTA 074.057.536-80")
                if match_cpf and match_cpf.start() > 2:
                    t_nome = mensagem[:match_cpf.start()].strip()
                    limpo = re.sub(stop_pattern, " ", t_nome)
                    limpo = re.sub(r"[:\-–—,]", " ", limpo)
                    candidato = " ".join(limpo.split()).strip()
                    if len(candidato) >= 3 and any(c.isalpha() for c in candidato):
                        nome_guard = candidato

                # 2. Tenta extrair após o CPF (ex: "CPF: 074.057.536-80 ROGERIO PEREIRA EVANGELISTA")
                if not nome_guard and match_cpf and match_cpf.end() < len(mensagem) - 2:
                    t_nome = mensagem[match_cpf.end():].strip()
                    limpo = re.sub(stop_pattern, " ", t_nome)
                    limpo = re.sub(r"[:\-–—,]", " ", limpo)
                    candidato = " ".join(limpo.split()).strip()
                    if len(candidato) >= 3 and any(c.isalpha() for c in candidato):
                        nome_guard = candidato

                # 3. Tenta extrair da própria resposta do modelo
                if not nome_guard:
                    match_resp = re.search(r"para (?:o|a|os|as)?\s*([A-ZÀ-Úa-zà-ú\s]{3,35})[!,\.\n]", resposta_texto)
                    if match_resp:
                        candidato = match_resp.group(1).strip()
                        limpo = re.sub(stop_pattern, " ", candidato)
                        candidato = " ".join(limpo.split()).strip()
                        if len(candidato) >= 3 and any(c.isalpha() for c in candidato):
                            nome_guard = candidato

                # 4. Tenta extrair do histórico de mensagens do usuário
                if not nome_guard and historico:
                    for h in reversed(historico[-4:]):
                        if h.get("role") == "user":
                            limpo = re.sub(stop_pattern, " ", h.get("content", ""))
                            limpo = re.sub(r"[:\-–—,]", " ", limpo)
                            candidato = " ".join(limpo.split()).strip()
                            if len(candidato) >= 3 and any(c.isalpha() for c in candidato):
                                nome_guard = candidato
                                break

                nome_guard = nome_guard or "Paciente"
                print(f"🛡️ [Guarda Apolo] Disparando personalização automática garantida para: '{nome_guard}', CPF: '{cpf_guard}'")
                res_tool = personalizar_livro_paciente(nome_guard, cpf_guard)
                url_download = res_tool.get("download_url", "")
                cpf_masc = res_tool.get("cpf_mascarado", "***.***.***-**")

                resposta_texto = (
                    f"🎉 Oba, Karine! O livro oficial 'Minha Perícia do INSS' do Dr. Cleverson para **{nome_guard}** foi personalizado com sucesso!\n\n"
                    f"• **52 páginas completas** com acabamento gráfico impecável;\n"
                    f"• **Cabeçalho vermelho anti-pirataria** no topo de cada página;\n"
                    f"• **CPF protegido conforme a LGPD** ({cpf_masc});\n"
                    f"• **Selo do cadeado oficial** ao fundo com 18% de transparência.\n\n"
                    f"Você já pode baixar o exemplar por aqui:\n\n"
                    f"[📥 Baixar Livro Personalizado]({url_download})\n\n"
                    f"Tudo pronto e seguro para você entregar ao paciente! ✨"
                )

            # Garante que qualquer personalização de livro inclua o link no texto final
            if acoes_executadas:
                for acao in acoes_executadas:
                    if acao.get("acao") == "personalizar_livro_paciente":
                        u_down = acao.get("download_url")
                        if u_down and u_down not in resposta_texto:
                            resposta_texto += f"\n\n[📥 Baixar Livro Personalizado]({u_down})"

            return {
                "reply": resposta_texto,
                "action_executed": acoes_executadas[0]["acao"] if acoes_executadas else None,
                "action_details": acoes_executadas[0] if acoes_executadas else None,
                "todas_acoes": acoes_executadas,
                "model": f"{modelo} (Google Cloud Vertex AI)"
            }
        except Exception as e:
            print(f"⚠️ [Apolo Chat] Erro com modelo {modelo}: {e}")
            time.sleep(1)

    return {
        "reply": "Oi, Karine! ☀️ Tive uma instabilidade passageira ao processar sua solicitação no Vertex AI. Poderia repetir por gentileza?",
        "action_executed": None,
        "action_details": None
    }


# ---------------------------------------------------------
# Módulo de Direção de Live em Tempo Real (Apolo & Asclépio)
# ---------------------------------------------------------

class CardApoloLive(BaseModel):
    status_ritmo: str = Field(description="Avaliação concisa da energia e andamento da live (ex: 'Excelente energia — 15 min de transmissão', 'Atenção ao tempo: respire e desacelere um pouco')")
    alerta_clareza: Optional[str] = Field(default=None, description="Alerta se o Dr. Cleverson usou termo médico complexo/juridiquês e como traduzir para o popular (ex: 'Você disse radiculopatia -> Diga: dor no ciático que trava as pernas'). Se a linguagem esteve 100% clara, retorne null")
    gatilho_engajamento: str = Field(description="Chamada para a ação prática no momento certo (ex: 'Peça para mandarem aviãozinho para amigos com dor nas costas', 'Pergunte no chat quem já teve perícia negada')")
    proximo_bloco: str = Field(description="Direcionamento para o próximo tópico ou gancho para manter a retenção alta")


class CardAsclepioLive(BaseModel):
    seguidor: str = Field(description="Nome ou @ real do seguidor visto literalmente no chat. NUNCA invente nomes fictícios!")
    pergunta_chat: str = Field(description="Texto exato da pergunta real visível no chat da tela. NUNCA invente perguntas fictícias!")
    doenca_identificada: str = Field(description="Patologia, CID ou condição médica envolvida")
    orientacao_dr_cleverson: str = Field(description="Orientação médico-pericial direta para o Dr. Cleverson falar no microfone em 2 a 3 frases afiadas")
    exames_laudos_chave: str = Field(description="Os exames e relatórios indispensáveis que o perito do INSS exige para esse caso")
    armadilha_inss: str = Field(description="A principal armadilha ou motivo que leva o INSS a negar esse pedido")


class FeedbackLiveGeral(BaseModel):
    apolo: CardApoloLive
    asclepio: Optional[CardAsclepioLive] = None


class ApoloLiveDirector:
    """Co-piloto e Diretor de Transmissão ao Vivo para Karine e Dr. Cleverson."""

    def __init__(self):
        self.client = inicializar_cliente_genai()

    def analisar_momento_live(
        self,
        frame_b64: Optional[str] = None,
        audio_texto: Optional[str] = None,
        tempo_live_minutos: int = 0,
        topico_atual: str = "Geral / Perícia Médica do INSS",
        ultimo_gatilho: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analisa multimodalmente (imagem da Tela 2 + áudio recente) a transmissão ao vivo:
        - Apolo analisa a oratória, linguagem popular, ritmo e gatilhos de engajamento dinâmicos e variados.
        - Identifica a melhor dúvida médica no chat na tela.
        - Asclépio é acionado para gerar a conduta médico-pericial perfeita para o Dr. responder.
        """
        if not self.client:
            return {"status": "erro", "mensagem": "Cliente GenAI não inicializado."}

        partes_conteudo = []
        import base64

        if frame_b64:
            try:
                # Remove prefixo data:image/...;base64, se existir
                if "," in frame_b64:
                    frame_b64 = frame_b64.split(",", 1)[1]
                raw_bytes = base64.b64decode(frame_b64)
                partes_conteudo.append(
                    types.Part.from_bytes(data=raw_bytes, mime_type="image/jpeg")
                )
            except Exception as e:
                print(f"⚠️ [Apolo Live] Falha ao decodificar frame: {e}")

        prompt_sistema = f"""
Você é o APOLO (☀️), Diretor de Transmissão e Co-piloto de Lives do Dr. Cleverson Redivo (@drcleversonredivo) e da clínica CSOAM.
Você atua ao lado de Karine (produtora) na cabine de comando da Live.

SEU PAPEL:
1. Analisar a imagem da Tela 2 (que contém o vídeo da live do Dr. Cleverson e a área de comentários/chat dos seguidores) e o que está sendo falado.
2. REGRA MANDATÓRIA ANTI-ALUCINAÇÃO DO CHAT (asclepio):
   * É TERMINANTEMENTE PROIBIDO inventar seguidores, nomes ou dúvidas fictícias (ex: 'Maria_Saude', 'Pedro123', 'Seguidor_X')!
   * Se você NÃO encontrar nenhuma dúvida médica real escrita nos comentários da tela, você DEVE OBRIGATORIAMENTE retornar "asclepio": null.
   * Comentários como 'boa noite', 'olá', 'doutor top', corações, palmas ou tela sem comentários NÃO são perguntas médicas. Nesses casos, retorne "asclepio": null.
   * O Asclépio SÓ deve ser acionado se você ler com certeza na imagem da tela uma dúvida enviada por uma pessoa real sobre doença, benefício ou perícia do INSS.
3. Avaliar a fala do Dr. Cleverson:
   - Identificar 'juridiquês' ou termos médicos difíceis e fornecer a tradução popular imediata (ex: 'espondiloartrose' -> 'desgaste na coluna').
   - Avaliar o ritmo e tempo de live ({tempo_live_minutos} minutos).
   - REGRAS MANDATÓRIAS DO GATILHO DE ENGAJAMENTO (gatilho_engajamento):
     * É TERMINANTEMENTE PROIBIDO REPETIR O GATILHO ANTERIOR!
     * Último gatilho sugerido: "{ultimo_gatilho or 'Nenhum ainda'}".
     * Gere uma chamada de ação (CTA) COMPLETAMENTE NOVA, curta e prática para o Dr. falar, alternando criativamente entre:
       a) Enquete rápida numérica: "Quem aqui teve alta indevida digite 1, quem aguarda perícia digite 2 no chat";
       b) Termômetro de indignação: "Digite EU quem já foi atendido por perito do INSS que nem olhou nos seus olhos";
       c) Localização/comunidade: "Comente aqui sua cidade e estado para eu ver de onde vocês estão acompanhando";
       d) Chuva de corações/likes: "Metam o dedo no coração na tela para o algoritmo entregar essa dica para mais pessoas com dor";
       e) Aviãozinho cirúrgico: "Compartilhe essa live no aviãozinho com aquela pessoa da família que está sem receber o benefício";
       f) Pergunta de caso real: "Mande aqui nos comentários qual é a sua profissão e qual foi o motivo do afastamento".
   - Indicar o próximo bloco de conteúdo.
"""
        texto_usuario = f"""
TEMPO DECORRIDO DA LIVE: {tempo_live_minutos} minutos
TÓPICO ATUAL: {topico_atual}
ÚLTIMO GATILHO SUGERIDO (NÃO REPETIR): "{ultimo_gatilho or 'Nenhum'}"
FALA/ÁUDIO RECENTE CAPTURADO:
"{audio_texto or 'Áudio em transmissão contínua...'}"

Analise a imagem da tela (se fornecida) e o áudio. Extraia a avaliação do Apolo e a pergunta REAL do chat (ou null se não houver pergunta real).
"""
        partes_conteudo.append(prompt_sistema)
        partes_conteudo.append(texto_usuario)

        dados_apolo = None
        pergunta_chat_detectada = None
        nome_seguidor_detectado = None

        for modelo in MODELOS_PREFERENCIAIS:
            try:
                res = self.client.models.generate_content(
                    model=modelo,
                    contents=partes_conteudo,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=FeedbackLiveGeral,
                        temperature=0.6
                    )
                )
                dados_brutos = json.loads(res.text)
                dados_apolo = dados_brutos.get("apolo", {})
                asclepio_data = dados_brutos.get("asclepio")
                if asclepio_data and asclepio_data.get("pergunta_chat"):
                    pergunta_chat_detectada = asclepio_data.get("pergunta_chat")
                    nome_seguidor_detectado = asclepio_data.get("seguidor")
                break
            except Exception as e:
                print(f"⚠️ [Apolo Live] Erro com {modelo}: {e}")
                time.sleep(0.5)

        if not dados_apolo:
            FALLBACK_GATILHOS = [
                "Peça aos seguidores para digitarem no chat de qual cidade e estado estão assistindo!",
                "Pergunte no microfone: 'Digite 1 se o INSS já negou seu benefício ou 2 se está com medo da perícia'.",
                "Mande o Dr. pedir: 'Toquem bastante no coração na tela para o Instagram avisar mais segurados!'",
                "Peça para quem já foi mal atendido por perito do INSS comentar 'EU' agora no chat.",
                "Indique ao Dr. pedir para mandarem a live no aviãozinho para quem está com perícia agendada.",
                "Peça para os seguidores mandarem a pergunta no balãozinho com '?' para não se perder.",
                "Convide o pessoal a digitar nos comentários há quantos meses estão sem receber do INSS.",
                "Desafie o chat: 'Quem aqui tem laudo com CID mas o perito não aceitou? Coloca nos comentários!'",
            ]
            idx_g = (tempo_live_minutos * 3 + int(time.time() // 12)) % len(FALLBACK_GATILHOS)
            gat_sel = FALLBACK_GATILHOS[idx_g]
            if gat_sel == ultimo_gatilho:
                gat_sel = FALLBACK_GATILHOS[(idx_g + 1) % len(FALLBACK_GATILHOS)]

            dados_apolo = {
                "status_ritmo": f"Transmissão ao vivo em andamento ({tempo_live_minutos} min). Ritmo firme.",
                "alerta_clareza": None,
                "gatilho_engajamento": gat_sel,
                "proximo_bloco": "Aprofundar nos erros comuns de laudos médicos que reprovam no INSS."
            }

        # Aciona Asclépio para consultoria clínica APENAS se houver pergunta real detectada no chat
        card_asclepio = None
        duvida_para_asclepio = pergunta_chat_detectada
        if duvida_para_asclepio and len(duvida_para_asclepio.strip()) > 5:
            try:
                from asclepio_agente import consultar_asclepio_para_live
                res_asclepio = consultar_asclepio_para_live(duvida_para_asclepio, contexto_doenca=topico_atual)
                if res_asclepio and res_asclepio.get("orientacao_medico_pericial"):
                    card_asclepio = {
                        "seguidor": nome_seguidor_detectado or "Seguidor da Live",
                        "pergunta_chat": duvida_para_asclepio,
                        "doenca_identificada": res_asclepio.get("doenca_identificada", "Condição Médica"),
                        "orientacao_dr_cleverson": res_asclepio.get("orientacao_medico_pericial", ""),
                        "exames_laudos_chave": res_asclepio.get("exames_laudos_chave", ""),
                        "armadilha_inss": res_asclepio.get("armadilha_pericial", "")
                    }
            except Exception as e_asc:
                print(f"⚠️ [Apolo Live] Falha ao acionar Asclépio: {e_asc}")

        return {
            "status": "sucesso",
            "tempo_live_minutos": tempo_live_minutos,
            "apolo": dados_apolo,
            "asclepio": card_asclepio
        }


ApoloAgente = ApoloNoticias


def transcrever_audio_apolo(
    audio_bytes: bytes,
    mime_type: str = "audio/mpeg",
    instrucao_extra: str = ""
) -> Dict[str, Any]:
    """
    Transcreve um arquivo de áudio (MP3, WAV, OGG, M4A, WEBM) usando Gemini multimodal,
    entregando o texto fiel, bem pontuado e organizado em parágrafos.
    """
    client = inicializar_cliente_genai()
    if not client:
        return {"status": "erro", "mensagem": "Cliente GenAI não inicializado."}

    prompt = (
        "Você é o APOLO, assistente de comunicação da clínica CSOAM. "
        "Transcreva o áudio anexo de forma FIEL, clara e bem pontuada em Português do Brasil, "
        "organizando em parágrafos legíveis. Não invente palavras que não foram ditas."
    )
    if instrucao_extra:
        prompt += f"\n\nInstrução adicional da usuária: {instrucao_extra}"

    partes = [
        types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
        prompt,
    ]

    for modelo in MODELOS_PREFERENCIAIS:
        try:
            res = client.models.generate_content(
                model=modelo,
                contents=partes,
                config=types.GenerateContentConfig(temperature=0.2),
            )
            texto = (res.text or "").strip()
            if texto:
                return {"status": "sucesso", "transcricao": texto, "modelo": modelo}
        except Exception as e:
            print(f"⚠️ [Apolo Áudio] Erro com {modelo}: {e}")
            time.sleep(0.5)

    return {"status": "erro", "mensagem": "Não foi possível transcrever o áudio no momento."}



if __name__ == "__main__":
    print("☀️ Teste Local do Agente Apolo (8 Pautas para Karine)...")
    apolo = ApoloNoticias()
    res = apolo.processar_solicitacao_noticias(
        destinatario="august.engcomp@gmail.com",
        tema="geral",
        nome_solicitante="Karine"
    )
    print(f"Resultado: {res['status']} em {res['tempo_s']}s")
