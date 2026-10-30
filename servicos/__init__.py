"""
Pacote de Serviços Auxiliares — BioPerícia AI / CSOAM
Contém conectores externos e utilitários de agenda.
"""

import os
import sys

DIR_SERVICOS = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.abspath(os.path.join(DIR_SERVICOS, ".."))

for d in [DIR_SERVICOS, DIR_RAIZ]:
    if d not in sys.path:
        sys.path.insert(0, d)
