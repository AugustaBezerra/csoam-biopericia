"""
Backend em Nuvem · BioPerícia AI (CSOAM)
----------------------------------------
Serviço HTTP (Cloud Run) que conecta:
1. Firebase Firestore (estado em tempo real do site)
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


def processar_triagem_hermes(
    db: firestore.Client,
    pericia_id: str,
    arquivos: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Fluxo em nuvem quando documentos são enviados no site:
    1. Registra novos arquivos enviados (se houver) na coleção `documentos` do Firestore.
    2. Atualiza a perícia para Pasta 02 (Em processamento).
    3. Executa os agentes disponíveis e retorna o resumo para o site.
    """
    if arquivos:
        for arq in arquivos:
            db.collection("documentos").add(
                {
                    "periciaId": pericia_id,
                    "nomeArquivo": arq.get("nome", "documento"),
                    "mimeType": arq.get("mimeType", "application/octet-stream"),
                    "categoria": "triagem-hermes",
                    "dataDocumento": arq.get("dataDocumento", ""),
                    "legibilidade": "legivel",
                    "paginas": 1,
                    "criadoEm": firestore.SERVER_TIMESTAMP,
                }
            )
        db.collection("pericias").document(pericia_id).update(
            {"pasta": "02", "status": "Em processamento"}
        )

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
