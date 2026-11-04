"""
Conector de Banco de Dados — Supabase / PostgreSQL (BioPerícia AI)
"""

import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://plpwpsbzmyqkqjtfncla.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

_supabase_client: Client | None = None

def obter_supabase() -> Client:
    """Retorna uma instância única autenticada do cliente Supabase."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client

    if not SUPABASE_KEY:
        print("⚠️ [Supabase] SUPABASE_KEY não configurada no arquivo .env. Operando em modo de espera.")
    
    try:
        _supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY or "anon_placeholder")
        return _supabase_client
    except Exception as e:
        print(f"⚠️ [Supabase] Erro ao conectar com Supabase: {e}")
        return None
