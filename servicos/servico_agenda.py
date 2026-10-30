#!/usr/bin/env python3
"""
📅 SERVIÇO DE AGENDA E GOOGLE MEET — CSOAM
Gerencia a criação de eventos na Google Agenda e links de videoconferência no Google Meet
utilizando a autorização oficial em token.json sob o fuso horário de Manaus (UTC-4).
"""

import os
import uuid
import re
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from zoneinfo import ZoneInfo
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Fuso horário operacional da clínica CSOAM
FUSO_MANAUS = ZoneInfo("America/Manaus")
SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/calendar'
]

# Destinatários padrão para a agenda (Aldrya e Augusta)
DESTINATARIOS_AGENDA_PADRAO = [
    "august.engcomp@gmail.com",
    "aldryasocial@gmail.com"
]


class ServicoGoogleAgenda:
    """Interface direta com a Google Calendar API para agendamentos e reuniões."""

    def __init__(self, caminho_token: str = "token.json"):
        self.caminho_token = caminho_token
        self.service = self._obter_servico()

    def _obter_servico(self):
        if not os.path.exists(self.caminho_token):
            raise FileNotFoundError(f"Arquivo de credenciais '{self.caminho_token}' não encontrado.")
        creds = Credentials.from_authorized_user_file(self.caminho_token, SCOPES)
        return build('calendar', 'v3', credentials=creds)

    @staticmethod
    def interpretar_data_hora(texto_data_hora: str) -> datetime:
        """
        Converte expressões em linguagem natural ('amanhã às 15:00', '21/10 às 14h', '2026-10-21T15:00:00')
        em um objeto datetime sob o fuso horário de Manaus.
        """
        agora = datetime.now(FUSO_MANAUS)
        texto = texto_data_hora.strip().lower()

        # Caso já seja ISO
        try:
            dt = datetime.fromisoformat(texto)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=FUSO_MANAUS)
            return dt
        except Exception:
            pass

        # Detecta dia
        data_base = agora.date()
        if "amanhã" in texto or "amanha" in texto:
            data_base = data_base + timedelta(days=1)
        elif "depois de amanhã" in texto or "depois de amanha" in texto:
            data_base = data_base + timedelta(days=2)
        elif "hoje" in texto:
            data_base = data_base
        else:
            # Procura formato DD/MM ou DD/MM/YYYY
            m_data = re.search(r'(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?', texto)
            if m_data:
                dia = int(m_data.group(1))
                mes = int(m_data.group(2))
                ano = int(m_data.group(3)) if m_data.group(3) else agora.year
                if ano < 100:
                    ano += 2000
                data_base = datetime(ano, mes, dia).date()

        # Detecta hora e minuto
        hora = 14
        minuto = 0
        # Padrões: 15:30, 15h30, 15h, 9:00, 9h
        m_hora = re.search(r'(\d{1,2})(?:[:hH](\d{2})|[:hH])?', texto)
        if m_hora:
            hora = int(m_hora.group(1))
            if m_hora.group(2):
                minuto = int(m_hora.group(2))

        return datetime(
            year=data_base.year,
            month=data_base.month,
            day=data_base.day,
            hour=hora,
            minute=minuto,
            tzinfo=FUSO_MANAUS
        )

    def criar_teleconsulta(
        self,
        nome_paciente: str,
        data_hora: datetime,
        duracao_minutos: int = 30,
        email_paciente: Optional[str] = None,
        email_medico: Optional[str] = None,
        observacoes: str = ""
    ) -> Dict[str, Any]:
        """
        Cria um evento no Google Calendar com videoconferência Google Meet ativa.
        Adiciona a equipe (Aldrya, Augusta, e opcionais) na lista de participantes.
        """
        inicio = data_hora
        fim = inicio + timedelta(minutes=duracao_minutos)

        # Monta participantes
        participantes: List[Dict[str, str]] = [
            {"email": e} for e in DESTINATARIOS_AGENDA_PADRAO
        ]
        if email_medico:
            participantes.append({"email": email_medico})
        if email_paciente:
            participantes.append({"email": email_paciente})

        # Descrição rica do evento
        descricao_evento = f"""🩺 TELECONSULTA MÉDICA PERICIAL — CSOAM
Paciente: {nome_paciente.upper()}
Duração Prevista: {duracao_minutos} minutos
Horário Oficial de Manaus: {inicio.strftime('%d/%m/%Y às %H:%M')}

📋 Orientações:
- Dr. Cleverson Redivo / Equipe Médica Pericial
- Serviço Social: Aldrya (Assistente Social)
- Gestão & Tecnologia: Augusta
- O paciente deve apresentar documento com foto e relatórios/exames médicos originais.

{observacoes}

Criado automaticamente pelo agente Íris 🌈 (CSOAM IA).
""".strip()

        request_id = str(uuid.uuid4())
        corpo_evento = {
            'summary': f"🩺 Teleconsulta: {nome_paciente.upper()}",
            'description': descricao_evento,
            'start': {
                'dateTime': inicio.isoformat(),
                'timeZone': 'America/Manaus'
            },
            'end': {
                'dateTime': fim.isoformat(),
                'timeZone': 'America/Manaus'
            },
            'attendees': participantes,
            'conferenceData': {
                'createRequest': {
                    'requestId': request_id,
                    'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                }
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'email', 'minutes': 24 * 60},
                    {'method': 'popup', 'minutes': 30},
                    {'method': 'popup', 'minutes': 10}
                ]
            }
        }

        # Insere evento solicitando criação do Google Meet (conferenceDataVersion=1)
        evento = self.service.events().insert(
            calendarId='primary',
            body=corpo_evento,
            conferenceDataVersion=1,
            sendUpdates='all'
        ).execute()

        link_meet = evento.get('hangoutLink', '')
        link_calendar = evento.get('htmlLink', '')
        evento_id = evento.get('id', '')

        return {
            "status": "criado",
            "evento_id": evento_id,
            "paciente": nome_paciente,
            "inicio_formatado": inicio.strftime("%d/%m/%Y às %H:%M"),
            "fim_formatado": fim.strftime("%H:%M"),
            "data_inicio": inicio,
            "data_fim": fim,
            "link_meet": link_meet,
            "link_calendar": link_calendar,
            "participantes": [p["email"] for p in participantes]
        }

    def remover_evento(self, evento_id: str) -> bool:
        """Exclui um evento do Google Calendar (útil para testes ou cancelamentos)."""
        try:
            self.service.events().delete(calendarId='primary', eventId=evento_id).execute()
            return True
        except Exception as e:
            print(f"⚠️ Erro ao remover evento {evento_id}: {e}")
            return False
