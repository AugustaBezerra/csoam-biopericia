#!/usr/bin/env python3
"""
Teste de Conexão com o Google Drive via OAuth2 (Conta Pessoal).
Autoriza o acesso e verifica a pasta 'SISTEMA_DOCUMENTOS_CLINICA'.
"""

import os
import sys
from google.auth.transport.requests import Request
from googleapiclient.errors import HttpError
# Escopo completo para gerenciar arquivos e pastas no Drive
SCOPES = ['https://www.googleapis.com/auth/drive']

def autenticar_drive():
    """Autentica o usuário via OAuth2 e retorna o serviço do Google Drive."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = None
    caminho_token = "token.json"
    caminho_credentials = "credentials.json"

    if not os.path.exists(caminho_credentials):
        print(f"❌ ERRO: Arquivo '{caminho_credentials}' não encontrado no diretório atual!")
        sys.exit(1)

    # Se houver token via variável de ambiente, salva/atualiza token.json
    token_env = os.environ.get("GOOGLE_DRIVE_TOKEN_JSON")
    if token_env:
        try:
            with open(caminho_token, "w", encoding="utf-8") as f:
                f.write(token_env)
        except Exception as e_env:
            print(f"⚠️ Aviso ao salvar token da variável de ambiente: {e_env}")

    # Verifica se já existe um token salvo
    if os.path.exists(caminho_token):
        try:
            creds = Credentials.from_authorized_user_file(caminho_token, SCOPES)
        except Exception as e:
            print(f"⚠️ Token existente inválido: {e}. Gerando novo login...")
            creds = None

    # Se não houver credencial válida, abre o fluxo de login
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Tentando atualizar credencial expirada via refresh_token...")
            try:
                creds.refresh(Request())
            except Exception as e_ref:
                print(f"⚠️ Não foi possível renovar o token automaticamente ({e_ref}).")
                print("🔄 Iniciando novo fluxo de autorização...")
                creds = None

        if not creds or not creds.valid:
            if os.environ.get("K_SERVICE") or (not os.environ.get("DISPLAY") and not sys.stdin.isatty()):
                msg_erro = "Token do Google Drive expirado ou revogado no ambiente em nuvem (Cloud Run). É necessário reautenticar localmente e atualizar a revisão."
                print(f"❌ ERRO CRÍTICO: {msg_erro}")
                raise RuntimeError(msg_erro)

            print("\n🌐 INICIANDO LOGIN COM O GOOGLE...")
            print("👉 Uma janela do navegador será aberta para você autorizar o acesso ao seu Google Drive.")
            try:
                from google_auth_oauthlib.flow import InstalledAppFlow
            except ImportError:
                print("❌ ERRO: Biblioteca 'google-auth-oauthlib' não encontrada para gerar novo login interativo.")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(caminho_credentials, SCOPES)
            creds = flow.run_local_server(port=0, prompt='consent')

        # Salva o token gerado para não precisar fazer login toda vez
        with open(caminho_token, 'w', encoding='utf-8') as token_file:
            token_file.write(creds.to_json())
        print("✅ Credencial salva com sucesso em 'token.json'!")

    service = build('drive', 'v3', credentials=creds)
    return service

def testar_pastas():
    print("=" * 70)
    print("🔌 TESTANDO CONEXÃO COM O GOOGLE DRIVE")
    print("=" * 70)

    try:
        service = autenticar_drive()
        print("\n🎉 Conectado com sucesso à sua conta do Google Drive!")

        # 1. Procura a pasta principal SISTEMA_DOCUMENTOS_CLINICA
        print("\n🔍 Procurando pasta 'SISTEMA_DOCUMENTOS_CLINICA' no seu Drive...")
        query = "name = 'SISTEMA_DOCUMENTOS_CLINICA' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        res = service.files().list(q=query, fields="files(id, name)").execute()
        pastas = res.get('files', [])

        if not pastas:
            print("⚠️ Pasta 'SISTEMA_DOCUMENTOS_CLINICA' não foi encontrada!")
            print("👉 Verifique se você criou exatamente com esse nome no seu Google Drive.")
            return

        id_principal = pastas[0]['id']
        print(f"✅ Pasta encontrada: '{pastas[0]['name']}' (ID: {id_principal})")

        # 2. Lista o que tem dentro da pasta principal
        print("\n📂 Verificando subpastas dentro de 'SISTEMA_DOCUMENTOS_CLINICA':")
        query_sub = f"'{id_principal}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        res_sub = service.files().list(q=query_sub, fields="files(id, name)").execute()
        subpastas = res_sub.get('files', [])

        for sub in subpastas:
            print(f"   📁 Subpasta: {sub['name']} (ID: {sub['id']})")

            # Se for a 01_ENTRADA_PACIENTES, verifica se tem paciente lá dentro
            if "01_ENTRADA" in sub['name'].upper():
                q_pacientes = f"'{sub['id']}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
                res_pacientes = service.files().list(q=q_pacientes, fields="files(id, name)").execute()
                pacientes = res_pacientes.get('files', [])
                for p in pacientes:
                    print(f"      ↳ 👤 Paciente aguardando: '{p['name']}'")

        print("\n" + "=" * 70)
        print("🚀 TESTE DE CONEXÃO CONCLUÍDO COM SUCESSO TOTAL!")
        print("=" * 70)

    except HttpError as error:
        print(f"❌ Erro na API do Google Drive: {error}")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    testar_pastas()
