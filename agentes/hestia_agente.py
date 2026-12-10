"""
Agente Héstia · Serviço Social (CSOAM)
--------------------------------------
Placeholder reservado para implementação pela Domy via Git.

Responsabilidade:
- Analisar documentos socioeconômicos e familiares triados pelo Hermes.
- Gerar rascunho de parecer social para revisão na aba "Héstia" do site.
- Contribuir com os domínios sociais do IFBrA.
"""


def executar_hestia(pericia_id: str, documentos: list[dict]) -> dict:
    """Ponto de entrada esperado pelo backend em nuvem."""
    return {
        "agente": "Héstia",
        "pericia_id": pericia_id,
        "status": "aguardando_implementacao",
        "rascunho": "",
    }
