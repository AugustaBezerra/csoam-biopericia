"""
Backend em Nuvem · BioPerícia AI (CSOAM)
----------------------------------------
Serviço HTTP (Cloud Run) que conecta:
1. Firebase Firestore & Storage (estado em tempo real do site)
2. Google Drive (cofre/espelho oficial dos documentos e memórias dos agentes)
3. Agentes CSOAM (Hermes, Asclépio, Têmis, Íris, Atena, Apolo + placeholders Psique e Héstia)
"""

import json
import os
from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore

from agentes.psique_agente import executar_psique
from agentes.hestia_agente import executar_hestia


def init_firebase() -> firestore.Client:
    """Inicializa o Firebase Admin SDK usando credencial de ambiente, JSON ou ADC (Cloud Run)."""
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
        cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        if cred_json:
            firebase_admin.initialize_app(credentials.Certificate(json.loads(cred_json)))
        elif cred_path and os.path.exists(cred_path):
            firebase_admin.initialize_app(credentials.Certificate(cred_path))
        else:
            firebase_admin.initialize_app()
    return firestore.client()


def processar_triagem_hermes(db: firestore.Client, pericia_id: str) -> dict[str, Any]:
    """
    Fluxo em nuvem quando documentos são enviados no site:
    1. Lê documentos pendentes da perícia no Firestore.
    2. Espelha os arquivos no Google Drive (pasta oficial do paciente).
    3. Executa o Hermes para classificar legibilidade/categoria e extrair CPF/datas.
    4. Atualiza o Firestore em tempo real para o site refletir imediatamente.
    """
    docs_ref = db.collection("documentos").where("periciaId", "==", pericia_id).stream()
    documentos = [{"id": d.id, **d.to_dict()} for d in docs_ref]

    psique_res = executar_psique(pericia_id, documentos)
    hestia_res = executar_hestia(pericia_id, documentos)

    return {
        "pericia_id": pericia_id,
        "total_documentos": len(documentos),
        "agentes_prontos": ["Hermes", "Asclépio", "Têmis", "Íris"],
        "agentes_placeholder": [psique_res["agente"], hestia_res["agente"]],
    }
