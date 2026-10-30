#!/usr/bin/env python3
"""
Script de autenticação unificada para Google Drive + Google Calendar.
Atualiza o token.json para permitir que a Íris crie reuniões no Google Meet e agende na Google Agenda.
"""

import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/calendar'
]

def autenticar_google(caminho_credentials="credentials.json", caminho_token="token.json", forcar=False):
    creds = None

    if not os.path.exists(caminho_credentials):
        print(f"❌ ERRO: Arquivo '{caminho_credentials}' não encontrado!")
        sys.exit(1)

    precisa_autorizar = forcar

    if os.path.exists(caminho_token) and not forcar:
        try:
            creds = Credentials.from_authorized_user_file(caminho_token, SCOPES)
            # Testa chamada real na Calendar API para validar escopo
            service_test = build('calendar', 'v3', credentials=creds)
            service_test.calendarList().list().execute()
        except Exception as e:
            print(f"⚠️ Permissão da Agenda necessária ({e}). Iniciando autorização...")
            precisa_autorizar = True

    if precisa_autorizar:
        print("\n" + "="*70)
        print("🌐 INICIANDO AUTORIZAÇÃO DO GOOGLE CALENDAR + GOOGLE MEET...")
        print("👉 Uma janela do navegador será aberta para você aprovar o acesso à Agenda da clínica.")
        print("="*70 + "\n")
        flow = InstalledAppFlow.from_client_secrets_file(caminho_credentials, SCOPES)
        creds = flow.run_local_server(port=0, prompt='consent')

        with open(caminho_token, 'w', encoding='utf-8') as f:
            f.write(creds.to_json())
        print("✅ Credencial atualizada com sucesso em 'token.json' com Drive + Calendar!")

    service_drive = build('drive', 'v3', credentials=creds)
    service_calendar = build('calendar', 'v3', credentials=creds)
    return service_drive, service_calendar

if __name__ == '__main__':
    autenticar_google()
