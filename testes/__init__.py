"""
Scripts de Validação e Teste — BioPerícia AI / CSOAM
"""

import os
import sys

DIR_TESTES = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.abspath(os.path.join(DIR_TESTES, ".."))
DIR_AGENTES = os.path.join(DIR_RAIZ, "agentes")

for d in [DIR_TESTES, DIR_RAIZ, DIR_AGENTES]:
    if d not in sys.path:
        sys.path.insert(0, d)
