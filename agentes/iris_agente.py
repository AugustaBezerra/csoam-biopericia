#!/usr/bin/env python3
"""
🌈 ÍRIS — AGENTE DE TRIAGEM INTERATIVA E COMUNICAÇÃO CLÍNICA (CSOAM)
Agente de Inteligência Artificial para:
- Diagnóstico Inteligente de Falhas Visuais em Documentos de Pacientes
- Redação Humanizada e Didática de Mensagens Prontas para WhatsApp
- Notificação Executiva para a Recepção/Secretárias via E-mail HTML
- Conexão e Feedback Imediato entre Hermes, Asclépio e a Equipe Humana
"""

import os
import sys
import json
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google.genai import types

from hermes_agente import inicializar_cliente_genai, MODELOS_PREFERENCIAIS
from iris_memoria import IrisMemoria

load_dotenv()

# Configurações de Envio da Íris
IRIS_EMAIL = os.getenv("IRIS_EMAIL_REMETENTE", "iris.mensageira.csoam@gmail.com")
IRIS_PASSWORD = os.getenv("IRIS_APP_PASSWORD", "ukwnlvkieebfgsmu").replace(" ", "")
DESTINATARIOS_PADRAO = [
    e.strip() for e in os.getenv("IRIS_DESTINATARIOS_NOTIFICACAO", "august.engcomp@gmail.com,aldryasocial@gmail.com").split(",") if e.strip()
]


# ---------------------------------------------------------
# Estruturas Tipadas da Íris (Pydantic)
# ---------------------------------------------------------

class AnalisePendenciaItem(BaseModel):
    arquivo: str = Field(description="Nome original do arquivo (ex: IMG-20260304-WA0144.jpeg)")
    tipo_doc: str = Field(description="Tipo de documento (ex: Laudo Médico, Receita, Exame)")
    diagnostico_falha: str = Field(description="Explicação técnica do problema (ex: Corte do carimbo/CRM na borda inferior, desfoque na assinatura, sombra cobrindo a data)")
    instrucao_correcao_paciente: str = Field(description="Orientação simples de como o paciente deve tirar a nova foto para ficar perfeita")


class ComunicadoIrisData(BaseModel):
    assunto_email: str = Field(description="Assunto do e-mail direto e informativo com emoji e nome do paciente")
    status_geral: str = Field(description="'SUCESSO_TOTAL' se não houver pendências, ou 'PENDENCIAS_ENCONTRADAS' se houver fotos ruins")
    resumo_executivo_secretaria: str = Field(description="Resumo de 2 a 3 linhas para o Serviço Social entender a situação do paciente num piscar de olhos")
    analise_pendencias: list[AnalisePendenciaItem] = Field(default=[], description="Lista detalhada dos arquivos que falharam na auditoria")
    mensagem_whatsapp_pronta: str = Field(description="Mensagem carinhosa, clara e educada em português brasileiro, pronta para o Serviço Social copiar e colar no WhatsApp do paciente")
    orientacoes_secretaria: str = Field(description="Recomendações internas para o Serviço Social sobre este caso")


# ---------------------------------------------------------
# Agente Íris
# ---------------------------------------------------------

class IrisMensageira:
    """Agente de Comunicação e Triagem Interativa da CSOAM."""

    def __init__(self):
        self.client = inicializar_cliente_genai()
        self.memoria = IrisMemoria()
        try:
            from servico_agenda import ServicoGoogleAgenda
            self.agenda = ServicoGoogleAgenda()
        except Exception as e:
            print(f"⚠️ [Íris] Agenda não inicializada no momento: {e}")
            self.agenda = None

    def redigir_comunicado_ia(self, nome_paciente, total_documentos, aprovados, ilegiveis, dados_asclepio=None, parecer_temis=None, is_atualizacao=False):
        """
        Raciocínio da IA Íris:
        Analisa os erros detectados pelo Hermes e redige a mensagem personalizada para o paciente
        e o briefing executivo para o Serviço Social e coordenação.
        """
        if not self.client:
            raise RuntimeError("Cliente GenAI não inicializado na Íris.")

        diretrizes_memoria = self.memoria.obter_instrucoes_comunicacao()

        prompt_sistema = f"""
Você é Íris, a Deusa Mensageira e Agente de Comunicação da clínica CSOAM (Saúde Ocupacional e Assistência Médica).
Sua missão é atuar como o canal de suporte ao Serviço Social (Assistente Social Aldrya) e à Coordenação da clínica, traduzindo análises técnicas em comunicação humana, empática e acolhedora.

REGRAS DE CONDUTA DA ÍRIS:
1. EMPATIA E EDUCAÇÃO: Pacientes periciais e de saúde ocupacional costumam ser pessoas simples, enfermas ou idosas. Fale com clareza, respeito e gentileza.
2. MENSAGEM DE WHATSAPP PRONTA:
   - A mensagem deve estar perfeitamente formatada para ser copiada e colada na conversa do WhatsApp com o paciente.
   - Se for ATUALIZAÇÃO DE DOSSIÊ (novos documentos adicionados a paciente já cadastrado): Informe gentilmente que os novos documentos foram recebidos e incorporados com sucesso ao prontuário/dossiê pericial existente.
   - Se houver pendências: Aponte com gentileza qual documento precisa de nova foto, explique o motivo de forma simples (ex: carimbo cortado, foto escura) e dê dicas práticas de como tirar uma foto nítida.
   - Se NÃO houver pendências (100% aprovado): Agradeça o paciente e confirme que os documentos foram recebidos com sucesso e já estão em análise com o médico perito para a consulta.
3. ORIENTAÇÕES PARA O SERVIÇO SOCIAL E EQUIPE:
   - Forneça orientações práticas para o Serviço Social sobre prioridades, prazos ou cuidados especiais com este caso.
   - DIRETRIZ DE CONDUTA: Aldrya atua como ASSISTENTE SOCIAL (Serviço Social). NUNCA a chame de "recepcionista" ou "secretária". Dirija-se sempre de forma institucional e respeitosa: "Ao Serviço Social", "À equipe de acolhimento social" ou "À coordenação".
4. ORIENTAÇÃO JURÍDICO-PREVIDENCIÁRIA DA TÊMIS (MUITO IMPORTANTE PARA PACIENTES SEM ADVOGADO):
   - Se a Têmis apontou um benefício sugerido e um checklist probatório (ex: trazer Carteira de Trabalho, comprovante de rescisão/desemprego, boletim de ocorrência de acidente, exames antigos), inclua um lembrete claro, gentil e acolhedor na mensagem do WhatsApp para que o paciente já traga esses documentos no dia da consulta!

{diretrizes_memoria}
"""

        info_caso = {
            "paciente": nome_paciente,
            "tipo_atendimento": "ATUALIZAÇÃO DE DOSSIÊ (Novos documentos incorporados ao histórico)" if is_atualizacao else "PRIMEIRA TRIAGEM DO PACIENTE",
            "total_documentos": total_documentos,
            "aprovados": aprovados,
            "quantidade_pendencias": len(ilegiveis),
            "documentos_com_problema": [
                {
                    "arquivo": il.get("arquivo_original", ""),
                    "tipo": il.get("tipo_documento", ""),
                    "motivo_falha": il.get("motivo_legibilidade", ""),
                    "alertas": il.get("alertas", "")
                }
                for il in ilegiveis
            ],
            "dados_periciais_asclepio": dados_asclepio or "Análise pericial concluída.",
            "parecer_juridico_temis": {
                "beneficio_sugerido": parecer_temis.beneficio_sugerido if hasattr(parecer_temis, 'beneficio_sugerido') else str(parecer_temis),
                "checklist_documental": parecer_temis.checklist_documental_obrigatorio if hasattr(parecer_temis, 'checklist_documental_obrigatorio') else []
            } if parecer_temis else "Não informado"
        }

        prompt_conteudo = f"""
{prompt_sistema}

DADOS DA AUDITORIA DO DOSSIÊ:
{json.dumps(info_caso, ensure_ascii=False, indent=2)}

Analise os dados e gere a estrutura completa do Comunicado da Íris conforme o esquema tipado.
"""

        for tentativa in range(1, 4):
            for modelo in MODELOS_PREFERENCIAIS:
                try:
                    res = self.client.models.generate_content(
                        model=modelo,
                        contents=[prompt_conteudo],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=ComunicadoIrisData,
                            temperature=0.2
                        )
                    )
                    dados_json = json.loads(res.text)
                    return ComunicadoIrisData(**dados_json), modelo
                except Exception as e:
                    time.sleep(1.5 * tentativa)
                    continue

        raise RuntimeError("Íris não conseguiu redigir o comunicado da triagem.")

    def construir_html_email(self, comunicado: ComunicadoIrisData, nome_paciente, total_docs, aprovados, origem="OrientaPrev"):
        """Gera o e-mail em HTML responsivo com identidade visual premium da CSOAM."""
        tem_pendencias = comunicado.status_geral == "PENDENCIAS_ENCONTRADAS" or len(comunicado.analise_pendencias) > 0
        cor_status = "#D93025" if tem_pendencias else "#1E8E3E"
        titulo_status = "⚠️ Ação Necessária: Pendências Encontradas" if tem_pendencias else "✅ Dossiê Aprovado com 100% de Sucesso"
        banner_bg = "#FFF5F5" if tem_pendencias else "#F2F9F4"

        # Tabela de pendências se houver
        html_tabela_pendencias = ""
        if comunicado.analise_pendencias:
            linhas_p = ""
            for p in comunicado.analise_pendencias:
                linhas_p += f"""
                <tr style="border-bottom: 1px solid #ECEFF1;">
                    <td style="padding: 10px; font-weight: bold; color: #37474F;">{p.arquivo}</td>
                    <td style="padding: 10px; color: #546E7A;">{p.tipo_doc}</td>
                    <td style="padding: 10px; color: #C62828;">{p.diagnostico_falha}</td>
                </tr>
                """
            html_tabela_pendencias = f"""
            <div style="margin-top: 20px;">
                <h3 style="color: #002B49; font-size: 14px; margin-bottom: 8px;">📋 Detalhes dos Documentos com Problema:</h3>
                <table style="width: 100%; border-collapse: collapse; font-size: 13px; background: #FAFAFA; border: 1px solid #CFD8DC; border-radius: 6px;">
                    <thead>
                        <tr style="background: #ECEFF1; text-align: left; color: #455A64;">
                            <th style="padding: 8px 10px;">Arquivo</th>
                            <th style="padding: 8px 10px;">Tipo</th>
                            <th style="padding: 8px 10px;">Diagnóstico da Falha</th>
                        </tr>
                    </thead>
                    <tbody>
                        {linhas_p}
                    </tbody>
                </table>
            </div>
            """

        # Caixa destacada para Copiar e Colar no WhatsApp
        msg_whatsapp_html = comunicado.mensagem_whatsapp_pronta.replace("\n", "<br/>")

        html_final = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{comunicado.assunto_email}</title>
        </head>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #F0F4F8; margin: 0; padding: 24px; color: #263238;">
            <div style="max-width: 620px; margin: 0 auto; background: #FFFFFF; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 14px rgba(0,0,0,0.08); border: 1px solid #E0E0E0;">
                
                <!-- Topo Institucional -->
                <div style="background: linear-gradient(135deg, #002B49 0%, #006699 100%); padding: 22px 28px; color: #FFFFFF;">
                    <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; opacity: 0.85; margin-bottom: 4px;">CSOAM — Triagem Clínica Automatizada</div>
                    <h1 style="margin: 0; font-size: 20px; font-weight: 700;">🌈 Íris — Comunicado da Triagem</h1>
                </div>

                <!-- Banner de Status -->
                <div style="background-color: {banner_bg}; border-left: 5px solid {cor_status}; padding: 14px 24px;">
                    <div style="font-size: 15px; font-weight: bold; color: {cor_status};">{titulo_status}</div>
                    <div style="font-size: 13px; color: #455A64; margin-top: 3px;">
                        Paciente: <b>{nome_paciente.upper()}</b> | Unidade/Origem: <b style="color: #006699;">{origem}</b> | Total: <b>{total_docs}</b> arquivos | Aprovados: <b>{aprovados}</b> | Pendências: <b>{len(comunicado.analise_pendencias)}</b>
                    </div>
                </div>

                <div style="padding: 24px 28px;">
                    <!-- Resumo Executivo -->
                    <div style="font-size: 14px; line-height: 1.6; color: #37474F;">
                        {comunicado.resumo_executivo_secretaria}
                    </div>

                    <!-- Caixa do WhatsApp (COPIAR E COLAR) -->
                    <div style="margin-top: 22px; background: #E8F5E9; border: 1.5px dashed #2E7D32; border-radius: 8px; padding: 18px 20px;">
                        <div style="display: flex; align-items: center; margin-bottom: 10px;">
                            <span style="font-size: 16px; margin-right: 6px;">💬</span>
                            <span style="font-weight: bold; color: #1B5E20; font-size: 14px; text-transform: uppercase; letter-spacing: 0.5px;">Mensagem Pronta para o Paciente no WhatsApp:</span>
                        </div>
                        <div style="font-size: 12px; color: #558B2F; margin-bottom: 10px;">
                            👉 <i>Basta selecionar o texto abaixo, copiar (Ctrl+C) e colar na conversa com o paciente:</i>
                        </div>
                        <div style="background: #FFFFFF; border: 1px solid #C8E6C9; border-radius: 6px; padding: 14px; font-size: 13.5px; line-height: 1.6; color: #1B5E20; font-family: sans-serif;">
                            {msg_whatsapp_html}
                        </div>
                    </div>

                    <!-- Detalhes dos Documentos com Problema -->
                    {html_tabela_pendencias}

                    <!-- Orientações para o Serviço Social -->
                    <div style="margin-top: 22px; background: #FFF9C4; border-left: 4px solid #FBC02D; padding: 12px 16px; border-radius: 4px;">
                        <div style="font-weight: bold; font-size: 12.5px; color: #F57F17; margin-bottom: 3px;">💡 Orientação para o Serviço Social:</div>
                        <div style="font-size: 13px; color: #5D4037; line-height: 1.5;">{comunicado.orientacoes_secretaria}</div>
                    </div>

                    <!-- Rodapé do Card -->
                    <div style="margin-top: 26px; padding-top: 16px; border-top: 1px solid #ECEFF1; font-size: 11.5px; color: #90A4AE; text-align: center;">
                        Os arquivos aprovados e a Ficha Pericial Sintética (gerada pelo <b>Asclépio</b>) já estão organizados na pasta <code>03_PACIENTES_ORGANIZADOS</code> no Google Drive.<br/>
                        Enviado automaticamente por <b>Íris (IA de Triagem e Comunicação)</b>.
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        return html_final

    def enviar_email(self, assunto, corpo_html, destinatarios=None):
        """Dispara o e-mail via servidor SMTP oficial do Gmail com TLS."""
        alvos = destinatarios or DESTINATARIOS_PADRAO
        if not alvos:
            print("⚠️ [Íris] Nenhum destinatário configurado para envio de e-mail.")
            return False

        if not IRIS_EMAIL or not IRIS_PASSWORD:
            print("⚠️ [Íris] Credenciais de e-mail ausentes no ambiente.")
            return False

        msg = MIMEMultipart("alternative")
        msg["From"] = f"Íris — Assistente CSOAM 🌈 <{IRIS_EMAIL}>"
        msg["To"] = ", ".join(alvos)
        msg["Subject"] = assunto

        parte_html = MIMEText(corpo_html, "html", "utf-8")
        msg.attach(parte_html)

        try:
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(IRIS_EMAIL, IRIS_PASSWORD)
                server.send_message(msg)
            print(f"✨ [Íris] E-mail enviado com sucesso para: {', '.join(alvos)}")
            return True
        except Exception as e:
            print(f"❌ [Íris] Falha ao enviar e-mail via SMTP: {e}")
            return False

    def processar_notificacao_dossie(self, nome_paciente, total_documentos, aprovados, ilegiveis, dados_asclepio=None, parecer_temis=None, destinatarios=None, is_atualizacao=False, origem="OrientaPrev"):
        """
        Ciclo completo da Íris:
        1. Raciocina e redige o comunicado via IA.
        2. Monta o e-mail HTML executivo.
        3. Dispara a notificação para a secretária.
        """
        print("\n" + "=" * 75)
        print(f"🌈 ÍRIS — AGENTE DE TRIAGEM E COMUNICAÇÃO ASSUMINDO A NOTIFICAÇÃO ({origem})...")
        print("=" * 75)

        inicio = time.time()
        print(f"🧠 [Íris] Analisando {len(ilegiveis)} pendências e redigindo mensagem acolhedora para o paciente...")
        comunicado, modelo = self.redigir_comunicado_ia(
            nome_paciente=nome_paciente,
            total_documentos=total_documentos,
            aprovados=aprovados,
            ilegiveis=ilegiveis,
            dados_asclepio=dados_asclepio,
            parecer_temis=parecer_temis,
            is_atualizacao=is_atualizacao
        )
        tempo = time.time() - inicio
        print(f"✅ [Íris] Comunicado redigido com sucesso via {modelo} em {tempo:.1f}s!")

        print("🎨 [Íris] Montando e-mail executivo com caixa 'Copiar e Colar WhatsApp'...")
        corpo_html = self.construir_html_email(comunicado, nome_paciente, total_documentos, aprovados, origem=origem)

        assunto_envio = comunicado.assunto_email
        if f"[{origem}]" not in assunto_envio and f"({origem})" not in assunto_envio:
            assunto_envio = f"{assunto_envio} [{origem}]"

        print(f"📤 [Íris] Despachando notificação para a equipe ({origem})...")
        sucesso = self.enviar_email(assunto_envio, corpo_html, destinatarios=destinatarios)
        return sucesso, comunicado

    # -----------------------------------------------------
    # Telemedicina e Google Meet / Google Agenda
    # -----------------------------------------------------

    def agendar_teleconsulta(
        self,
        nome_paciente: str,
        data_hora_texto: str,
        duracao_minutos: int = 30,
        email_paciente: str = None,
        email_medico: str = None,
        observacoes: str = ""
    ) -> dict:
        """
        Cria evento na Google Agenda, gera link do Google Meet e prepara as mensagens.
        """
        if not self.agenda:
            from servico_agenda import ServicoGoogleAgenda
            self.agenda = ServicoGoogleAgenda()

        dt = self.agenda.interpretar_data_hora(data_hora_texto)
        res = self.agenda.criar_teleconsulta(
            nome_paciente=nome_paciente,
            data_hora=dt,
            duracao_minutos=duracao_minutos,
            email_paciente=email_paciente,
            email_medico=email_medico,
            observacoes=observacoes
        )

        msg_whatsapp = self.redigir_mensagem_whatsapp_agendamento(
            nome_paciente=nome_paciente,
            data_hora_formatada=res["inicio_formatado"],
            link_meet=res["link_meet"]
        )

        res["mensagem_whatsapp"] = msg_whatsapp
        return res

    def redigir_mensagem_whatsapp_agendamento(self, nome_paciente: str, data_hora_formatada: str, link_meet: str) -> str:
        """
        Gera mensagem acolhedora, clara e humanizada pronta para copiar e colar no WhatsApp.
        """
        primeiro_nome = nome_paciente.strip().split()[0].capitalize()
        msg = (
            f"Olá, {primeiro_nome}! Tudo bem? Esperamos que sim! 🌸\n\n"
            f"Passando para confirmar que sua teleconsulta médica com o *Dr. Cleverson* na CSOAM está agendada com sucesso! 🩺\n\n"
            f"📅 *Data e Horário:* {data_hora_formatada} (Horário de Manaus)\n"
            f"🔗 *Link da Sala Virtual (Google Meet):*\n{link_meet}\n\n"
            f"📌 *Dicas importantes para sua consulta:*\n"
            f"1. No dia e horário marcados, basta clicar no link acima pelo celular ou computador para entrar na sala;\n"
            f"2. Conecte-se uns 5 minutinhos antes para testar seu áudio e vídeo;\n"
            f"3. Tenha em mãos seu documento oficial com foto e seus laudos/exames médicos recentes.\n\n"
            f"Qualquer dúvida que você tiver, nossa equipe está à sua inteira disposição. Desejamos uma excelente consulta! ✨"
        )
        return msg

    def construir_html_confirmacao_agendamento(self, resultado_agendamento: dict) -> str:
        """Gera e-mail HTML executivo de confirmação de agendamento para o Serviço Social e coordenação."""
        paciente = resultado_agendamento.get("paciente", "").upper()
        inicio_formatado = resultado_agendamento.get("inicio_formatado", "")
        fim_formatado = resultado_agendamento.get("fim_formatado", "")
        link_meet = resultado_agendamento.get("link_meet", "")
        link_calendar = resultado_agendamento.get("link_calendar", "")
        msg_whatsapp = resultado_agendamento.get("mensagem_whatsapp", "").replace("\n", "<br/>")

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Teleconsulta Agendada • {paciente}</title>
        </head>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #F0F4F8; margin: 0; padding: 24px; color: #263238;">
            <div style="max-width: 620px; margin: 0 auto; background: #FFFFFF; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 14px rgba(0,0,0,0.08); border: 1px solid #E0E0E0;">
                
                <!-- Topo Institucional -->
                <div style="background: linear-gradient(135deg, #00875A 0%, #0052CC 100%); padding: 22px 28px; color: #FFFFFF;">
                    <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; opacity: 0.9; margin-bottom: 4px;">CSOAM — Telemedicina & Agendamento</div>
                    <h1 style="margin: 0; font-size: 20px; font-weight: 700;">🌈 Íris — Teleconsulta Agendada com Sucesso!</h1>
                </div>

                <!-- Banner de Confirmação -->
                <div style="background-color: #E3FCEF; border-left: 5px solid #00875A; padding: 14px 24px;">
                    <div style="font-size: 15px; font-weight: bold; color: #006644;">✅ Sala Virtual do Google Meet Ativa & Integrada na Agenda</div>
                    <div style="font-size: 13px; color: #42526E; margin-top: 3px;">
                        Paciente: <b>{paciente}</b> | Horário de Manaus: <b>{inicio_formatado} às {fim_formatado}</b>
                    </div>
                </div>

                <div style="padding: 24px 28px;">
                    <!-- Acesso Rápido -->
                    <table width="100%" cellspacing="0" cellpadding="0" style="margin-bottom: 20px;">
                        <tr>
                            <td width="48%" style="background: #F4F5F7; border-radius: 8px; padding: 14px; text-align: center; border: 1px solid #DFE1E6;">
                                <div style="font-size: 11px; text-transform: uppercase; color: #6B778C; font-weight: bold;">Sala do Google Meet</div>
                                <div style="margin-top: 8px;">
                                    <a href="{link_meet}" target="_blank" style="display: inline-block; background: #00875A; color: #FFFFFF; text-decoration: none; padding: 8px 14px; border-radius: 6px; font-weight: bold; font-size: 12.5px;">🔗 Acessar Reunião</a>
                                </div>
                            </td>
                            <td width="4%"></td>
                            <td width="48%" style="background: #F4F5F7; border-radius: 8px; padding: 14px; text-align: center; border: 1px solid #DFE1E6;">
                                <div style="font-size: 11px; text-transform: uppercase; color: #6B778C; font-weight: bold;">Google Agenda</div>
                                <div style="margin-top: 8px;">
                                    <a href="{link_calendar}" target="_blank" style="display: inline-block; background: #0052CC; color: #FFFFFF; text-decoration: none; padding: 8px 14px; border-radius: 6px; font-weight: bold; font-size: 12.5px;">📅 Ver na Agenda</a>
                                </div>
                            </td>
                        </tr>
                    </table>

                    <!-- Caixa do WhatsApp (COPIAR E COLAR) -->
                    <div style="margin-top: 20px; background: #E8F5E9; border: 1.5px dashed #2E7D32; border-radius: 8px; padding: 18px 20px;">
                        <div style="display: flex; align-items: center; margin-bottom: 10px;">
                            <span style="font-size: 16px; margin-right: 6px;">💬</span>
                            <span style="font-weight: bold; color: #1B5E20; font-size: 14px; text-transform: uppercase; letter-spacing: 0.5px;">Mensagem Pronta para o WhatsApp do Paciente:</span>
                        </div>
                        <div style="font-size: 12px; color: #558B2F; margin-bottom: 10px;">
                            👉 <i>Basta selecionar o texto abaixo, copiar (Ctrl+C) e colar na conversa com o paciente:</i>
                        </div>
                        <div style="background: #FFFFFF; border: 1px solid #C8E6C9; border-radius: 6px; padding: 14px; font-size: 13.5px; line-height: 1.6; color: #1B5E20; font-family: sans-serif;">
                            {msg_whatsapp}
                        </div>
                    </div>

                    <!-- Orientações -->
                    <div style="margin-top: 22px; background: #FFF9C4; border-left: 4px solid #FBC02D; padding: 12px 16px; border-radius: 4px;">
                        <div style="font-weight: bold; font-size: 12.5px; color: #F57F17; margin-bottom: 3px;">💡 Logística da Chamada:</div>
                        <div style="font-size: 13px; color: #5D4037; line-height: 1.5;">
                            • O Serviço Social e a coordenação já foram sincronizados na Google Agenda.<br/>
                            • Convidados cadastrados entram diretamente sem precisar de aprovação.<br/>
                            • Se o paciente acessar via link avulso no WhatsApp, apenas o médico na sala precisa apertar "Permitir", liberando o Serviço Social e a coordenação de qualquer esforço manual.
                        </div>
                    </div>

                    <!-- Rodapé do Card -->
                    <div style="margin-top: 26px; padding-top: 16px; border-top: 1px solid #ECEFF1; font-size: 11.5px; color: #90A4AE; text-align: center;">
                        Agendado automaticamente por <b>Íris (IA de Triagem e Comunicação)</b> • CSOAM
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        return html

    def notificar_agendamento(self, resultado_agendamento: dict, destinatarios: list = None) -> bool:
        """Dispara e-mail executivo com a confirmação da teleconsulta e mensagem do WhatsApp."""
        paciente = resultado_agendamento.get("paciente", "").upper()
        data_formatada = resultado_agendamento.get("inicio_formatado", "")
        assunto = f"🌈 [ÍRIS • TELECONSULTA] Google Meet & Agendamento Confirmado — {paciente} ({data_formatada})"
        corpo_html = self.construir_html_confirmacao_agendamento(resultado_agendamento)
        return self.enviar_email(assunto, corpo_html, destinatarios=destinatarios)


if __name__ == "__main__":
    print("🌈 Íris — Modo de Teste e Validação Estrutural (Sem envio de e-mails)")
    iris = IrisMensageira()
    caso_simulado = [
        {
            "arquivo_original": "FOTO_EXEMPLO_01.jpeg",
            "tipo_documento": "Relatório Médico",
            "motivo_legibilidade": "Carimbo inferior com data cortado na margem.",
            "alertas": "CRM cortado."
        }
    ]
    comunicado, mod = iris.redigir_comunicado_ia(
        nome_paciente="PACIENTE SIMULAÇÃO TESTE",
        total_documentos=10,
        aprovados=9,
        ilegiveis=caso_simulado,
        dados_asclepio="Exemplo de análise pericial simulada."
    )
    print(f"✅ Comunicação redigida com sucesso via {mod}!")
    print(f"Assunto: {comunicado.assunto_email}")
    print(f"Status: {comunicado.status_geral}")
    print(f"Orientações Impessoais: {comunicado.orientacoes_secretaria}")
