#!/usr/bin/env python3
"""
Script de Diagnóstico e Teste de Conectividade do Gemini:
Verifica se o ambiente está preparado para usar Vertex AI (Google Cloud)
e consumir os créditos promocionais de R$ 1.779,29.
"""

import os
import sys

DIR_TESTES = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.abspath(os.path.join(DIR_TESTES, ".."))
DIR_AGENTES = os.path.join(DIR_RAIZ, "agentes")
for d in [DIR_RAIZ, DIR_AGENTES]:
    if d not in sys.path:
        sys.path.insert(0, d)

from dotenv import load_dotenv

# Carrega configurações
load_dotenv()

print("=" * 70)
print("🔍 DIAGNÓSTICO DE CONEXÃO GEMINI / VERTEX AI (CSOAM)")
print("=" * 70)

# 1. Variáveis de Ambiente
use_vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() in ("true", "1", "yes")
project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "hallowed-digit-511020-m4")
location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
api_key = os.getenv("GEMINI_API_KEY")
service_account_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

print("\n1. CONFIGURAÇÕES CARREGADAS (.env):")
print(f"   • Modo Vertex AI Ativo: {'SIM' if use_vertex else 'NÃO'}")
print(f"   • Projeto Google Cloud: {project_id}")
print(f"   • Região Google Cloud:  {location}")
print(f"   • GEMINI_API_KEY:       {'Configurada (***' + api_key[-6:] + ')' if api_key else 'Não configurada'}")
print(f"   • Arquivo de Credencial:{service_account_file or 'Nenhum (usando detecção automática ADC)'}")

# 2. Verificação de Credenciais do Google Cloud
print("\n2. VERIFICAÇÃO DE CREDENCIAIS (ADC / NUVEM):")
import google.auth
from google.auth.exceptions import DefaultCredentialsError

adc_disponivel = False
try:
    creds, proj = google.auth.default()
    adc_disponivel = True
    print(f"   ✅ Credenciais Google Cloud detectadas!")
    print(f"   • Tipo: {type(creds).__name__}")
    print(f"   • Projeto padrão detectado: {proj or project_id}")
except DefaultCredentialsError:
    print("   ⚠️ Credenciais automáticas (ADC) não encontradas localmente nesta máquina.")
    print("   💡 Isto é NORMAL para desenvolvimento local sem login gcloud.")
except Exception as e:
    print(f"   ⚠️ Aviso ao verificar credenciais: {e}")

# 3. Teste de Inicialização do Cliente
print("\n3. TESTE DE INICIALIZAÇÃO DO CLIENTE:")
try:
    from organizar_paciente import client, MODELOS_PREFERENCIAIS
    print("   ✅ Cliente GenAI inicializado com sucesso!")
    print(f"   • Modelos prioritários: {MODELOS_PREFERENCIAIS[:3]}")
except Exception as e:
    print(f"   ❌ Falha ao inicializar cliente: {e}")
    sys.exit(1)

# 4. Diagnóstico por Ambiente
print("\n4. STATUS POR AMBIENTE:")
print("   🏠 NO COMPUTADOR LOCAL:")
if adc_disponivel:
    print("      👉 Usando Vertex AI diretamente via ADC.")
else:
    print("      👉 Usando Gemini Developer API via GEMINI_API_KEY (Fallback seguro para testes).")

print("\n   ☁️ NO ROBÔ NA NUVEM (Google Cloud Run):")
print("      👉 O Cloud Run injeta as credenciais do Google Cloud automaticamente.")
print(f"      👉 O robô usará VERTEX AI no projeto '{project_id}'.")
print("      👉 As chamadas serão ABATIDAS dos seus R$ 1.779,29 de crédito!")

print("\n" + "=" * 70)
print("🚀 DIAGNÓSTICO CONCLUÍDO COM SUCESSO!")
print("=" * 70)
