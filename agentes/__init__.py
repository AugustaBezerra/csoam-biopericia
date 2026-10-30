"""
Pacote de Agentes de Inteligência Artificial — BioPerícia AI / CSOAM
Contém os agentes especialistas: Hermes, Asclépio, Têmis, Íris, Atena e Apolo.
"""

import os
import sys

# Garante que o diretório de agentes e a raiz do projeto estejam disponíveis para importação
DIR_AGENTES = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.abspath(os.path.join(DIR_AGENTES, ".."))

for d in [DIR_AGENTES, DIR_RAIZ]:
    if d not in sys.path:
        sys.path.insert(0, d)
