#!/usr/bin/env python3
"""
👂 ESCUTA CONVERSACIONAL EM TEMPO REAL — CSOAM
Monitora continuamente a caixa de entrada do Gmail (iris.mensageira.csoam@gmail.com)
e responde de forma imediata (em segundos) a qualquer e-mail enviado pela equipe,
alternando automaticamente entre Atena (🦉) e Íris (🌈).
"""

import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
for sub in ["agentes", "servicos", "testes"]:
    p = os.path.join(PROJECT_ROOT, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from datetime import datetime
from atena_agente import AtenaMentora

def iniciar_escuta_continua(intervalo_segundos=10):
    print("=" * 70)
    print("👂 CSOAM • SERVIÇO DE ESCUTA CONVERSACIONAL EM TEMPO REAL")
    print("=" * 70)
    print(f"📡 Monitorando caixa postal a cada {intervalo_segundos} segundos...")
    print("💬 Você pode responder a qualquer e-mail da Atena ou da Íris agora!")
    print("   Pressione Ctrl+C para encerrar a qualquer momento.")
    print("-" * 70)

    atena = AtenaMentora()

    while True:
        try:
            # Executa a varredura e resposta imediata
            atena.processar_respostas_inbox()
        except KeyboardInterrupt:
            print("\n👋 Encerrando serviço de escuta conversacional.")
            break
        except Exception as e:
            print(f"⚠️ [Escuta] Erro no ciclo de checagem: {e}")

        time.sleep(intervalo_segundos)

if __name__ == "__main__":
    intervalo = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    iniciar_escuta_continua(intervalo_segundos=intervalo)
