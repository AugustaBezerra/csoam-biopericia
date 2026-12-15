"""
Backend em Nuvem · BioPerícia AI (CSOAM)
----------------------------------------
Serviço HTTP (Cloud Run) que conecta:
1. Firebase Firestore (estado em tempo real do site)
2. Google Drive (cofre/espelho oficial dos documentos e memórias dos agentes)
3. Agentes CSOAM (Hermes, Asclépio, Têmis, Íris, Atena, Apolo + placeholders Psique e Héstia)
"""

import base64
import io
import json
import os
import threading
from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore
from googleapiclient.http import MediaIoBaseUpload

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


def _obter_id_raiz_drive(service) -> str:
    """Localiza a pasta raiz SISTEMA_DOCUMENTOS_CLINICA no Google Drive, igual ao robo_drive.py."""
    id_env = os.getenv("DRIVE_PASTA_RAIZ_ID", "").strip()
    if id_env:
        return id_env
    q = (
        "name = 'SISTEMA_DOCUMENTOS_CLINICA' and "
        "mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    )
    res = service.files().list(q=q, fields="files(id, name)").execute()
    pastas = res.get("files", [])
    return pastas[0]["id"] if pastas else ""


def _subir_para_drive(paciente_nome: str, arquivos: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Envia os arquivos recebidos para 02_FILA_PROCESSAR/{paciente_nome} no Google Drive."""
    from robo_drive import (
        autenticar_drive,
        buscar_subpasta_por_nome,
        criar_pasta_drive,
    )

    service = autenticar_drive()
    id_raiz = _obter_id_raiz_drive(service)
    if not id_raiz:
        return []

    pasta_fila = buscar_subpasta_por_nome(service, "02_FILA_PROCESSAR", id_raiz)
    if not pasta_fila:
        pasta_fila = criar_pasta_drive(service, "02_FILA_PROCESSAR", id_raiz)

    nome_pasta = paciente_nome.strip() or "Paciente_Site"
    pasta_paciente = buscar_subpasta_por_nome(service, nome_pasta, pasta_fila["id"])
    if not pasta_paciente:
        pasta_paciente = criar_pasta_drive(service, nome_pasta, pasta_fila["id"])

    resultados = []
    for arq in arquivos:
        b64 = arq.get("conteudoBase64", "")
        if not b64:
            continue
        raw = base64.b64decode(b64)
        media = MediaIoBaseUpload(
            io.BytesIO(raw),
            mimetype=arq.get("mimeType", "application/octet-stream"),
            resumable=False,
        )
        created = (
            service.files()
            .create(
                body={"name": arq.get("nome", "documento"), "parents": [pasta_paciente["id"]]},
                media_body=media,
                fields="id, name, webViewLink",
            )
            .execute()
        )
        resultados.append(
            {
                "nome": created.get("name", arq.get("nome", "")),
                "driveId": created.get("id", ""),
                "webViewLink": created.get("webViewLink", ""),
            }
        )
    return resultados


def _buscar_pdfs_organizados(paciente_nome: str) -> list[dict[str, str]]:
    """Lista os PDFs gerados para o paciente dentro de 03_PACIENTES_ORGANIZADOS."""
    try:
        from robo_drive import autenticar_drive, buscar_subpasta_por_nome

        service = autenticar_drive()
        id_raiz = _obter_id_raiz_drive(service)
        if not id_raiz:
            return []
        pasta_org = buscar_subpasta_por_nome(service, "03_PACIENTES_ORGANIZADOS", id_raiz)
        if not pasta_org:
            return []

        q = "mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        res = service.files().list(q=q, fields="files(id, name)", pageSize=200).execute()
        alvo = paciente_nome.strip().lower()
        pastas = [f for f in res.get("files", []) if alvo in f.get("name", "").lower()]
        if not pastas:
            return []

        pasta_id = pastas[0]["id"]
        arqs = (
            service.files()
            .list(
                q=f"'{pasta_id}' in parents and trashed = false",
                fields="files(id, name, webViewLink)",
                orderBy="name",
            )
            .execute()
            .get("files", [])
        )
        return [
            {"nome": a.get("name", ""), "link": a.get("webViewLink", "")}
            for a in arqs
        ]
    except Exception:
        return []


def _disparar_robo_drive_bg(db: firestore.Client, pericia_id: str, paciente_nome: str):
    try:
        from robo_drive import processar_pasta_fila

        processar_pasta_fila()
        pdfs = _buscar_pdfs_organizados(paciente_nome)
        linhas_pdfs = "\n".join(
            f"- {p['nome']}: {p['link']}" if p["link"] else f"- {p['nome']}"
            for p in pdfs
        )
        relatorio_texto = (
            f"Paciente: {paciente_nome}\n"
            f"Status: Processado pelo Hermes em 03_PACIENTES_ORGANIZADOS.\n\n"
            f"Arquivos gerados ({len(pdfs)}):\n"
            f"{linhas_pdfs or 'Nenhum PDF listado ainda.'}"
        )
        db.collection("pericias").document(pericia_id).update(
            {
                "pasta": "03",
                "status": "Em aberto",
                "arquivosOrganizados": pdfs,
                "pareceres.Relatórios": relatorio_texto,
                "pareceres.Asclépio": (
                    f"ANÁLISE CLÍNICA · ASCLÉPIO\n"
                    f"Paciente: {paciente_nome}\n\n"
                    f"Os documentos clínicos organizados (Laudos, Receitas e Exames) estão disponíveis na aba Hermes · Documentos.\n"
                    f"Utilize este espaço para registrar ou revisar a avaliação médica, CIDs e nexo."
                ),
                "pareceres.Têmis": (
                    f"ANÁLISE PREVIDENCIÁRIA · TÊMIS\n"
                    f"Paciente: {paciente_nome}\n\n"
                    f"Os documentos previdenciários (INSS/CNIS e Ficha Sintética) estão disponíveis na aba Hermes · Documentos.\n"
                    f"Utilize este espaço para registrar ou revisar DII, qualidade de segurado e enquadramento."
                ),
                "pareceres.Íris": (
                    f"ATENDIMENTO & COMUNICAÇÃO · ÍRIS\n"
                    f"Paciente: {paciente_nome}\n\n"
                    f"Pasta organizada em 03_PACIENTES_ORGANIZADOS ({len(pdfs)} arquivo(s)).\n"
                    f"Sem pendências de comunicação registradas até o momento."
                ),
            }
        )
    except Exception as exc:
        db.collection("pericias").document(pericia_id).update(
            {
                "pareceres.Relatórios": (
                    f"Paciente: {paciente_nome}\n"
                    f"Erro ao processar no robo_drive: {exc}"
                )
            }
        )


def sincronizar_pasta02_firestore():
    """Após o loop do Drive rodar, atualiza no Firestore as perícias da Pasta 02 já organizadas em 03."""
    try:
        db = init_firebase()
        pendentes = db.collection("pericias").where("pasta", "==", "02").stream()
        for snap in pendentes:
            dados = snap.to_dict() or {}
            paciente_nome = dados.get("pacienteNome", "")
            if not paciente_nome:
                continue
            pdfs = _buscar_pdfs_organizados(paciente_nome)
            if not pdfs:
                continue
            linhas_pdfs = "\n".join(
                f"- {p['nome']}: {p['link']}" if p["link"] else f"- {p['nome']}"
                for p in pdfs
            )
            db.collection("pericias").document(snap.id).update(
                {
                    "pasta": "03",
                    "status": "Em aberto",
                    "arquivosOrganizados": pdfs,
                    "pareceres.Relatórios": (
                        f"Paciente: {paciente_nome}\n"
                        f"Status: Processado pelo Hermes em 03_PACIENTES_ORGANIZADOS.\n\n"
                        f"Arquivos gerados ({len(pdfs)}):\n"
                        f"{linhas_pdfs}"
                    ),
                    "pareceres.Asclépio": (
                        f"ANÁLISE CLÍNICA · ASCLÉPIO\n"
                        f"Paciente: {paciente_nome}\n\n"
                        f"Os documentos clínicos organizados (Laudos, Receitas e Exames) estão disponíveis na aba Hermes · Documentos.\n"
                        f"Utilize este espaço para registrar ou revisar a avaliação médica, CIDs e nexo."
                    ),
                    "pareceres.Têmis": (
                        f"ANÁLISE PREVIDENCIÁRIA · TÊMIS\n"
                        f"Paciente: {paciente_nome}\n\n"
                        f"Os documentos previdenciários (INSS/CNIS e Ficha Sintética) estão disponíveis na aba Hermes · Documentos.\n"
                        f"Utilize este espaço para registrar ou revisar DII, qualidade de segurado e enquadramento."
                    ),
                    "pareceres.Íris": (
                        f"ATENDIMENTO & COMUNICAÇÃO · ÍRIS\n"
                        f"Paciente: {paciente_nome}\n\n"
                        f"Pasta organizada em 03_PACIENTES_ORGANIZADOS ({len(pdfs)} arquivo(s)).\n"
                        f"Sem pendências de comunicação registradas até o momento."
                    ),
                }
            )
    except Exception:
        pass


def processar_triagem_hermes(
    db: firestore.Client,
    pericia_id: str,
    arquivos: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Fluxo em nuvem quando documentos são enviados no site:
    1. Envia os bytes reais para 02_FILA_PROCESSAR/{paciente} no Google Drive.
    2. Registra os documentos no Firestore com o link do Drive.
    3. Atualiza a perícia para Pasta 02 e grava o resumo na aba Relatórios.
    4. Dispara o robo_drive em segundo plano para gerar os 5 PDFs organizados.
    """
    pericia_snap = db.collection("pericias").document(pericia_id).get()
    pericia_data = pericia_snap.to_dict() or {}
    paciente_nome = pericia_data.get("pacienteNome", "Paciente_Site")

    if arquivos:
        drive_files = _subir_para_drive(paciente_nome, arquivos)
        drive_map = {d["nome"]: d for d in drive_files}

        for arq in arquivos:
            nome = arq.get("nome", "documento")
            info_drive = drive_map.get(nome, {})
            db.collection("documentos").add(
                {
                    "periciaId": pericia_id,
                    "nomeArquivo": nome,
                    "storageUrl": info_drive.get("webViewLink", ""),
                    "mimeType": arq.get("mimeType", "application/octet-stream"),
                    "categoria": "triagem-hermes",
                    "dataDocumento": arq.get("dataDocumento", ""),
                    "legibilidade": "legivel",
                    "paginas": 1,
                    "criadoEm": firestore.SERVER_TIMESTAMP,
                }
            )

        relatorio_texto = (
            f"Paciente: {paciente_nome}\n"
            f"Status: Enviado para 02_FILA_PROCESSAR no Google Drive ({len(arquivos)} arquivo(s)).\n"
            f"O robô Hermes está organizando os 5 PDFs e o relatório completo em 03_PACIENTES_ORGANIZADOS."
        )
        db.collection("pericias").document(pericia_id).update(
            {
                "pasta": "02",
                "status": "Em processamento",
                "pareceres.Relatórios": relatorio_texto,
            }
        )
        threading.Thread(
            target=_disparar_robo_drive_bg,
            args=(db, pericia_id, paciente_nome),
            daemon=True,
        ).start()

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
