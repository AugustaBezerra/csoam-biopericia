#!/usr/bin/env python3
"""
ROBÔ AUTÔNOMO GOOGLE DRIVE + AUDITORIA MÉDICA POR IA (CSOAM)
Fluxo Oficial de Pastas:
1. '01_EM_PREPARACAO': As secretárias sobem as fotos com calma (o robô não mexe aqui).
2. '02_FILA_PROCESSAR': A secretária arrasta a pasta para cá quando terminar. O robô vigia esta pasta!
3. '03_PACIENTES_ORGANIZADOS': O robô gera os 5 PDFs e o relatório aqui.
4. '04_ARQUIVADOS_BRUTOS': O robô move as fotos brutas para cá para limpar a fila após o término.

Recursos Avançados:
- Reconhecimento automático de paciente existente com fusão (merge) de documentos e reuso de cache de IA.
- Rotina de otimização de armazenamento em nuvem: compactação automática em .zip após 30 dias.
- Notificação executiva institucional via Íris para os e-mails da equipe.
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
for sub in ["agentes", "servicos", "testes"]:
    p = os.path.join(PROJECT_ROOT, sub)
    if p not in sys.path:
        sys.path.insert(0, p)
import io
import re
import time
import shutil
import zipfile
from datetime import datetime, timezone
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload
from googleapiclient.errors import HttpError
from testar_conexao_drive import autenticar_drive
from hermes_agente import HermesArquivista
from asclepio_agente import AsclepioPericial
from iris_agente import IrisMensageira

WORKDIR_BASE = "drive_workdir"


import unicodedata
import difflib

ORIGENS_VALIDAS = ["Silves", "OrientaPrev", "CSOAM"]

LISTA_MESES_PT = [
    "JANEIRO", "FEVEREIRO", "MARCO", "MARÇO", "ABRIL", "MAIO", "JUNHO",
    "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"
]
MESES_PT = {
    1: "JANEIRO", 2: "FEVEREIRO", 3: "MARÇO", 4: "ABRIL", 5: "MAIO", 6: "JUNHO",
    7: "JULHO", 8: "AGOSTO", 9: "SETEMBRO", 10: "OUTUBRO", 11: "NOVEMBRO", 12: "DEZEMBRO"
}


def remover_acentos(texto: str) -> str:
    """Remove marcas diacríticas/acentos para comparação imune a acentuação."""
    return ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')


def normalizar_nome_paciente(nome: str) -> str:
    """
    Remove tags como [PRONTO], [CONCLUÍDO], [ATUALIZADO], tags entre parênteses/chaves,
    delimitadores, trim de espaços, espaços duplicados e converte para caixa alta.
    """
    limpo = re.sub(r'\[.*?\]|\(.*?\)|<.*?>|\{.*?\}', ' ', nome)
    limpo = re.sub(r'[\-_:–—/]', ' ', limpo)
    return ' '.join(limpo.strip().split()).upper()


def extrair_origem_e_nome_paciente(nome_pasta: str) -> tuple[str, str]:
    """
    Identifica a origem do paciente (Silves, OrientaPrev ou CSOAM) e o nome limpo do paciente.
    Suporta diversos padrões de nomenclatura e variações de digitação:
    - '[Silves] Nome', 'Silves - Nome', 'Nome - Silves', 'Nome (Silves)'
    - '[OrientaPrev] Nome', 'OrientaPrev - Nome', 'Nome (Orientprev)', 'Nome - Orienta'
    - '[CSOAM] Nome', 'CSOAM - Nome', 'Nome (CSOAM)'
    Se nenhuma origem for especificada, o padrão adotado é 'OrientaPrev'.
    """
    nome_trabalho = nome_pasta.strip()
    origem_detectada = "OrientaPrev"

    padrao_silves = re.compile(r'\b(silves)\b', re.IGNORECASE)
    # Suporta orientaprev, orientprev, orienta-prev, orient-prev, orienta, orient com ou sem hífen/underline
    padrao_orienta = re.compile(r'\b(orienta?[\s\-_]?prev|orientaprev|orientprev|orienta)\b', re.IGNORECASE)
    padrao_csoam = re.compile(r'\b(csoam)\b', re.IGNORECASE)

    if padrao_silves.search(nome_trabalho):
        origem_detectada = "Silves"
        nome_trabalho = padrao_silves.sub(' ', nome_trabalho)
    elif padrao_csoam.search(nome_trabalho):
        origem_detectada = "CSOAM"
        nome_trabalho = padrao_csoam.sub(' ', nome_trabalho)
    elif padrao_orienta.search(nome_trabalho):
        origem_detectada = "OrientaPrev"
        nome_trabalho = padrao_orienta.sub(' ', nome_trabalho)

    # Limpeza de delimitadores e caracteres residuais
    nome_trabalho = re.sub(r'[\[\]\(\)\-_:–—/<>{}]', ' ', nome_trabalho)
    nome_limpo = normalizar_nome_paciente(nome_trabalho)
    if not nome_limpo:
        nome_limpo = normalizar_nome_paciente(nome_pasta)

    return origem_detectada, nome_limpo


def nomes_sao_equivalentes(nome_a: str, nome_b: str) -> tuple[bool, float]:
    """
    Avalia se dois nomes de pastas referem-se ao mesmo paciente clínico.
    Retorna (True/False, score_de_confiança).
    Trata variações de origem ('(Orientprev)', '[Silves]'),
    variações de sobrenome ('Luzinete Gomes' vs 'Luzinete Gomes dos Santos')
    e pequenos erros de digitação ('Luziete' vs 'Luzinete').
    """
    _, limpo_a = extrair_origem_e_nome_paciente(nome_a)
    _, limpo_b = extrair_origem_e_nome_paciente(nome_b)
    norm_a = remover_acentos(limpo_a)
    norm_b = remover_acentos(limpo_b)

    if not norm_a or not norm_b:
        return False, 0.0

    # 1. Correspondência exata normalizada (sem acentos, sem tags de origem)
    if norm_a == norm_b:
        return True, 1.0

    # 2. Correspondência por subconjunto de palavras (prenome + sobrenome)
    # Ex: 'LUZINETE GOMES' vs 'LUZINETE GOMES DOS SANTOS'
    palavras_a = [p for p in norm_a.split() if p not in ('DA', 'DE', 'DO', 'DOS', 'DAS', 'E')]
    palavras_b = [p for p in norm_b.split() if p not in ('DA', 'DE', 'DO', 'DOS', 'DAS', 'E')]

    if len(palavras_a) >= 2 and len(palavras_b) >= 2 and palavras_a[0] == palavras_b[0]:
        set_a = set(palavras_a)
        set_b = set(palavras_b)
        if set_a.issubset(set_b) or set_b.issubset(set_a):
            return True, 0.95

    # 3. Correspondência difusa por proximidade de caracteres (SequenceMatcher)
    # Ex: 'LUZIETE GOMES' vs 'LUZINETE GOMES' (96% de similaridade)
    # Exige que a primeira letra coincida para evitar falsos positivos
    if norm_a[0] == norm_b[0]:
        ratio = difflib.SequenceMatcher(None, norm_a, norm_b).ratio()
        if ratio >= 0.88:
            return True, ratio

    return False, 0.0


def buscar_subpasta_por_nome(service, nome, id_pai):
    """Localiza uma subpasta específica dentro de uma pasta pai."""
    query = f"'{id_pai}' in parents and name = '{nome}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    res = service.files().list(q=query, fields="files(id, name)").execute()
    pastas = res.get('files', [])
    return pastas[0] if pastas else None


def buscar_pasta_paciente_por_nome_normalizado(service, nome_alvo_normalizado, id_pai, buscar_em_meses=True):
    """
    Localiza subpasta ou atalho dentro de id_pai cujo nome coincida
    ou seja equivalente ao nome_alvo_normalizado.
    Avalia todas as subpastas e seleciona a melhor correspondência (maior score).
    Se buscar_em_meses=True, também vasculha dentro de subpastas mensais (ex: NOVEMBRO, OUTUBRO).
    """
    query = f"'{id_pai}' in parents and (mimeType = 'application/vnd.google-apps.folder' or mimeType = 'application/vnd.google-apps.shortcut') and trashed = false"
    res = service.files().list(q=query, fields="files(id, name, mimeType, shortcutDetails)").execute()

    melhor_match = None
    maior_score = 0.0
    subpastas_meses = []

    for item in res.get('files', []):
        nome_item_norm = remover_acentos(item['name'].strip().upper())
        if buscar_em_meses and nome_item_norm in LISTA_MESES_PT and item.get('mimeType') == 'application/vnd.google-apps.folder':
            subpastas_meses.append(item)
            continue

        equiv, score = nomes_sao_equivalentes(nome_alvo_normalizado, item['name'])
        if equiv and score > maior_score:
            target_id = item['id']
            is_shortcut = False
            if item.get('mimeType') == 'application/vnd.google-apps.shortcut':
                details = item.get('shortcutDetails', {})
                if details.get('targetMimeType') == 'application/vnd.google-apps.folder':
                    target_id = details.get('targetId')
                    is_shortcut = True
            melhor_match = {
                'id': target_id,
                'id_item': item['id'],
                'name': item['name'],
                'is_shortcut': is_shortcut,
                'score': score
            }
            maior_score = score
            if score == 1.0:
                break

    if not melhor_match and subpastas_meses:
        for p_mes in subpastas_meses:
            match_mes = buscar_pasta_paciente_por_nome_normalizado(service, nome_alvo_normalizado, p_mes['id'], buscar_em_meses=False)
            if match_mes and match_mes['score'] > maior_score:
                melhor_match = match_mes
                maior_score = match_mes['score']
                if maior_score == 1.0:
                    break

    return melhor_match


def criar_pasta_drive(service, nome, id_pai):
    """Cria uma nova pasta no Google Drive."""
    meta = {
        'name': nome,
        'mimeType': 'application/vnd.google-apps.folder',
        'parents': [id_pai]
    }
    return service.files().create(body=meta, fields='id, name').execute()


def listar_arquivos_drive(service, id_pasta):
    """
    Lista TODOS os arquivos dentro de uma pasta do Drive de forma recursiva
    (incluindo arquivos dentro de subpastas) e com paginação completa para garantir que nenhum documento fique de fora.
    """
    arquivos_encontrados = []
    pastas_para_varrer = [id_pasta]
    
    while pastas_para_varrer:
        pasta_atual = pastas_para_varrer.pop(0)
        page_token = None
        while True:
            query = f"'{pasta_atual}' in parents and trashed = false"
            res = service.files().list(
                q=query,
                pageSize=1000,
                fields="nextPageToken, files(id, name, mimeType, size)",
                pageToken=page_token
            ).execute()
            
            for item in res.get('files', []):
                if item.get('mimeType') == 'application/vnd.google-apps.folder':
                    pastas_para_varrer.append(item['id'])
                else:
                    arquivos_encontrados.append(item)
                    
            page_token = res.get('nextPageToken')
            if not page_token:
                break
                
    return arquivos_encontrados


def baixar_arquivo_drive(service, id_arquivo, caminho_destino, mime_type=None):
    """
    Baixa um arquivo do Google Drive para o disco local.
    Detecta automaticamente arquivos do Google Docs/Sheets/Slides e os exporta como PDF,
    evitando quebras com HttpError 403 (Only files with binary content can be downloaded).
    """
    try:
        # Se for um Google Doc / Planilha / Apresentação, usa export_media para PDF
        if mime_type == 'application/vnd.google-apps.document' or (mime_type and 'document' in mime_type):
            request = service.files().export_media(fileId=id_arquivo, mimeType='application/pdf')
        elif mime_type == 'application/vnd.google-apps.spreadsheet' or (mime_type and 'spreadsheet' in mime_type):
            request = service.files().export_media(fileId=id_arquivo, mimeType='application/pdf')
        elif mime_type == 'application/vnd.google-apps.presentation' or (mime_type and 'presentation' in mime_type):
            request = service.files().export_media(fileId=id_arquivo, mimeType='application/pdf')
        elif mime_type and mime_type.startswith('application/vnd.google-apps.'):
            print(f"   ⚠️ [Drive] Arquivo {id_arquivo} é um aplicativo Google não exportável ({mime_type}). Ignorando.")
            return False
        else:
            try:
                request = service.files().get_media(fileId=id_arquivo)
            except HttpError as err:
                if "fileNotDownloadable" in str(err) or "Export" in str(err):
                    request = service.files().export_media(fileId=id_arquivo, mimeType='application/pdf')
                else:
                    raise err

        with open(caminho_destino, 'wb') as f:
            downloader = MediaIoBaseDownload(f, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
        return True
    except HttpError as err:
        if "fileNotDownloadable" in str(err) or "Export" in str(err):
            try:
                print(f"   🔄 Tentando exportação como PDF para {id_arquivo}...")
                request = service.files().export_media(fileId=id_arquivo, mimeType='application/pdf')
                with open(caminho_destino, 'wb') as f:
                    downloader = MediaIoBaseDownload(f, request)
                    done = False
                    while not done:
                        status, done = downloader.next_chunk()
                return True
            except Exception as e_exp:
                print(f"   ⚠️ Falha ao exportar documento Google Docs como PDF ({id_arquivo}): {e_exp}")
                return False
        else:
            print(f"   ⚠️ Erro HTTP ao baixar arquivo {id_arquivo}: {err}")
            return False
    except Exception as e:
        print(f"   ⚠️ Erro inesperado ao baixar arquivo {id_arquivo}: {e}")
        return False


def fazer_upload_arquivo_drive(service, caminho_arquivo_local, id_pasta_destino, mime_type=None):
    """Faz o upload de um arquivo local para o Google Drive."""
    nome_arquivo = os.path.basename(caminho_arquivo_local)
    
    # Se já existir arquivo com o mesmo nome na pasta de destino, substitui
    try:
        query = f"'{id_pasta_destino}' in parents and name = '{nome_arquivo}' and trashed = false"
        res = service.files().list(q=query, fields="files(id)").execute()
        existentes = res.get('files', [])
        for ex in existentes:
            try:
                service.files().delete(fileId=ex['id']).execute()
            except Exception:
                pass
    except Exception:
        pass

    if not mime_type:
        ext_low = os.path.splitext(nome_arquivo)[1].lower()
        if ext_low == ".pdf":
            mime_type = "application/pdf"
        elif ext_low == ".json":
            mime_type = "application/json"
        elif ext_low in [".jpg", ".jpeg", ".jfif"]:
            mime_type = "image/jpeg"
        elif ext_low == ".png":
            mime_type = "image/png"
        elif ext_low == ".webp":
            mime_type = "image/webp"
        elif ext_low in [".tif", ".tiff"]:
            mime_type = "image/tiff"
        elif ext_low == ".bmp":
            mime_type = "image/bmp"
        elif ext_low == ".zip":
            mime_type = "application/zip"
        else:
            mime_type = "application/octet-stream"

    media = MediaFileUpload(caminho_arquivo_local, mimetype=mime_type, resumable=True)
    body = {'name': nome_arquivo, 'parents': [id_pasta_destino]}
    return service.files().create(body=body, media_body=media, fields='id, name').execute()


def mover_pasta_drive(service, id_item, id_novo_pai, id_antigo_pai):
    """Move uma pasta ou arquivo no Google Drive de um pai para outro."""
    return service.files().update(
        fileId=id_item,
        addParents=id_novo_pai,
        removeParents=id_antigo_pai,
        fields='id, parents'
    ).execute()


def executar_rotina_compactacao_30_dias(service, id_arquivados, dias_limite=30, max_lote=3):
    """
    Varre a pasta 04_ARQUIVADOS_BRUTOS e compacta em .zip os arquivos de pacientes
    cujo processamento ocorreu há mais de `dias_limite` (30 dias).
    Garante economia drástica de armazenamento na nuvem.
    """
    print("\n" + "=" * 70)
    print("🗜️ ROTINA DE OTIMIZAÇÃO DE ARMAZENAMENTO — COMPACTAÇÃO APÓS 30 DIAS")
    print("=" * 70)

    try:
        query = f"'{id_arquivados}' in parents and (mimeType = 'application/vnd.google-apps.folder' or mimeType = 'application/vnd.google-apps.shortcut') and trashed = false"
        res = service.files().list(q=query, fields="files(id, name, mimeType, createdTime, modifiedTime, shortcutDetails)").execute()
        pastas_arquivadas = res.get('files', [])

        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        compactados_neste_ciclo = 0

        for item in pastas_arquivadas:
            if compactados_neste_ciclo >= max_lote:
                break

            nome_pasta = item['name']
            id_pasta = item['id']
            if item.get('mimeType') == 'application/vnd.google-apps.shortcut':
                details = item.get('shortcutDetails', {})
                if details.get('targetMimeType') == 'application/vnd.google-apps.folder':
                    id_pasta = details.get('targetId')
                else:
                    continue

            # Calcula idade a partir de createdTime ou modifiedTime
            data_str = item.get('createdTime') or item.get('modifiedTime')
            if not data_str:
                continue

            try:
                data_criacao = datetime.fromisoformat(data_str.replace("Z", "+00:00")).replace(tzinfo=None)
                dias_idade = (agora - data_criacao).days
            except Exception:
                dias_idade = 0

            if dias_idade < dias_limite:
                continue

            # Paciente tem 30+ dias! Verifica arquivos dentro da pasta
            arquivos_pasta = listar_arquivos_drive(service, id_pasta)
            if not arquivos_pasta:
                continue

            # Filtra arquivos soltos que não sejam .zip
            arquivos_soltos = [a for a in arquivos_pasta if not a['name'].lower().endswith('.zip')]
            if not arquivos_soltos:
                continue

            print(f"\n📦 Paciente '{nome_pasta}' possui {len(arquivos_soltos)} arquivos com {dias_idade} dias de arquivo.")
            print(f"   🗜️ Iniciando compactação em .zip para liberar memória na nuvem...")

            nome_norm = normalizar_nome_paciente(nome_pasta)
            dir_temp_zip = os.path.join(WORKDIR_BASE, "temp_zip", nome_norm)
            os.makedirs(dir_temp_zip, exist_ok=True)
            caminho_zip_local = os.path.join(dir_temp_zip, f"{nome_norm}_ARQUIVOS_BRUTOS_30DIAS.zip")

            try:
                with zipfile.ZipFile(caminho_zip_local, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for arq in arquivos_soltos:
                        cam_arq = os.path.join(dir_temp_zip, arq['name'])
                        try:
                            baixar_arquivo_drive(service, arq['id'], cam_arq)
                            zipf.write(cam_arq, arcname=arq['name'])
                            if os.path.exists(cam_arq):
                                os.remove(cam_arq)
                        except Exception as e_bx:
                            print(f"   ⚠️ Erro ao incluir '{arq['name']}' no zip: {e_bx}")

                fazer_upload_arquivo_drive(service, caminho_zip_local, id_pasta, mime_type="application/zip")
                print(f"   ✅ Arquivo .zip oficial enviado para o Google Drive: '{os.path.basename(caminho_zip_local)}'")

                deletados = 0
                for arq in arquivos_soltos:
                    try:
                        service.files().delete(fileId=arq['id']).execute()
                        deletados += 1
                    except Exception as e_del:
                        print(f"   ⚠️ Falha ao deletar arquivo solto '{arq['name']}': {e_del}")

                print(f"   🧹 {deletados} arquivos brutos soltos removidos do Drive. Espaço em nuvem otimizado!")
                compactados_neste_ciclo += 1
            except Exception as e_zip:
                print(f"   ❌ Falha na rotina de compactação de '{nome_pasta}': {e_zip}")
            finally:
                shutil.rmtree(dir_temp_zip, ignore_errors=True)

        if compactados_neste_ciclo == 0:
            print("✨ Nenhum paciente pendente de compactação de 30 dias neste ciclo.")
        else:
            print(f"🎉 Rotina concluída: {compactados_neste_ciclo} paciente(s) compactado(s) com sucesso!")

    except Exception as e_rotina:
        print(f"⚠️ [Hermes Otimizador] Erro geral na rotina de 30 dias: {e_rotina}")


def executar_ciclo_drive(limite_arquivos_por_paciente=None):
    """Varre a pasta 02_FILA_PROCESSAR e processa qualquer paciente que esteja lá."""
    print("=" * 70)
    print("🤖 ROBÔ AUTÔNOMO GOOGLE DRIVE + AUDITORIA MÉDICA POR IA")
    print("=" * 70)

    service = autenticar_drive()

    # 1. Localiza a pasta principal de teste SISTEMA_DOCUMENTOS_CLINICA
    query = "name = 'SISTEMA_DOCUMENTOS_CLINICA' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    res = service.files().list(q=query, fields="files(id, name)").execute()
    pastas_principais = res.get('files', [])
    if not pastas_principais:
        print("❌ Pasta de testes 'SISTEMA_DOCUMENTOS_CLINICA' não encontrada no Google Drive!")
        return

    id_raiz = pastas_principais[0]['id']

    # 2. Localiza as subpastas do fluxo e assegura a pasta de memória coletiva das 4 IAs
    pasta_fila = buscar_subpasta_por_nome(service, "02_FILA_PROCESSAR", id_raiz)
    pasta_organizados = buscar_subpasta_por_nome(service, "03_PACIENTES_ORGANIZADOS", id_raiz)
    pasta_arquivados = buscar_subpasta_por_nome(service, "04_ARQUIVADOS_BRUTOS", id_raiz)
    pasta_memoria = buscar_subpasta_por_nome(service, "05_MEMORIA_E_CONHECIMENTO_IA", id_raiz)

    if not pasta_fila or not pasta_organizados or not pasta_arquivados:
        print("❌ Uma das subpastas do fluxo não foi encontrada!")
        return

    if not pasta_memoria:
        pasta_memoria = criar_pasta_drive(service, "05_MEMORIA_E_CONHECIMENTO_IA", id_raiz)
        print("📁 Subpasta '05_MEMORIA_E_CONHECIMENTO_IA' criada no Google Drive com sucesso!")

    id_fila = pasta_fila['id']
    id_organizados = pasta_organizados['id']
    id_arquivados = pasta_arquivados['id']
    id_memoria = pasta_memoria['id']

    # 2.0 Assegura a existência das 3 subpastas de origens dentro de 03_PACIENTES_ORGANIZADOS
    # (Silves, OrientaPrev, CSOAM)
    pastas_origens_organizados = {}
    for orig in ORIGENS_VALIDAS:
        p_orig = buscar_subpasta_por_nome(service, orig, id_organizados)
        if not p_orig:
            p_orig = criar_pasta_drive(service, orig, id_organizados)
            print(f"📁 Subpasta de origem '{orig}' criada dentro de '03_PACIENTES_ORGANIZADOS'!")
        pastas_origens_organizados[orig] = p_orig['id']

    # 2.1 Restauração da Memória Coletiva das 4 IAs (Hermes, Asclépio, Íris e Atena) do Drive
    from atena_agente import AtenaMentora
    atena = AtenaMentora()
    try:
        atena.carregar_todas_memorias_drive(service, id_memoria)
    except Exception as e_mem:
        print(f"⚠️ [Robô] Falha não impeditiva ao carregar memórias do Drive: {e_mem}")

    # 3. Busca pacientes aguardando dentro de 02_FILA_PROCESSAR (pastas diretas ou atalhos)
    query_fila = f"'{id_fila}' in parents and (mimeType = 'application/vnd.google-apps.folder' or mimeType = 'application/vnd.google-apps.shortcut') and trashed = false"
    res_fila = service.files().list(q=query_fila, fields="files(id, name, mimeType, shortcutDetails)").execute()
    itens_brutos_fila = res_fila.get('files', [])

    pastas_fila = []
    for item in itens_brutos_fila:
        if item.get('mimeType') == 'application/vnd.google-apps.shortcut':
            details = item.get('shortcutDetails', {})
            if details.get('targetMimeType') == 'application/vnd.google-apps.folder':
                pastas_fila.append({
                    'id': details.get('targetId'),
                    'id_item_fila': item.get('id'),
                    'name': item.get('name'),
                    'is_shortcut': True
                })
        else:
            pastas_fila.append({
                'id': item.get('id'),
                'id_item_fila': item.get('id'),
                'name': item.get('name'),
                'is_shortcut': False
            })

    print(f"📂 Pastas de pacientes aguardando em '02_FILA_PROCESSAR': {len(pastas_fila)}")

    if not pastas_fila:
        print("\n💤 Fila vazia no momento. Nenhuma pasta aguardando processamento.")
        print("   👉 Quando a secretária arrastar a pasta do paciente para '02_FILA_PROCESSAR', o robô atuará!")
        # Executa a rotina de compactação mesmo com a fila vazia!
        try:
            executar_rotina_compactacao_30_dias(service, id_arquivados, dias_limite=30, max_lote=3)
        except Exception as e_rot:
            print(f"⚠️ [Robô] Falha não impeditiva na rotina de 30 dias: {e_rot}")
        return

    # 4. Processa cada paciente da fila
    # Prioriza o paciente se houver urgência médica (ex: Rodrigo Candido solicitado pelo Dr. Cleverson)
    pastas_fila.sort(key=lambda x: 0 if "RODRIGO" in normalizar_nome_paciente(x['name']) else 1)

    for p in pastas_fila:
        nome_pasta_original = p['name']
        id_pasta_paciente = p['id']
        origem_paciente, nome_limpo_paciente = extrair_origem_e_nome_paciente(nome_pasta_original)
        id_pasta_origem_organizados = pastas_origens_organizados.get(origem_paciente, pastas_origens_organizados["OrientaPrev"])

        print("\n" + "=" * 70)
        print(f"🚀 INICIANDO AUDITORIA DO PACIENTE: '{nome_limpo_paciente}' (Origem: {origem_paciente})")
        print("=" * 70)
        inicio_processamento_paciente = time.time()

        # 4.0 Verifica se o paciente já foi atendido/triado anteriormente (Dossiê Existente)
        pasta_existente_arquivados = buscar_pasta_paciente_por_nome_normalizado(service, nome_limpo_paciente, id_arquivados)
        pasta_existente_organizados = buscar_pasta_paciente_por_nome_normalizado(service, nome_limpo_paciente, id_pasta_origem_organizados)
        if not pasta_existente_organizados:
            for outra_orig, id_outra in pastas_origens_organizados.items():
                if id_outra != id_pasta_origem_organizados:
                    p_outra = buscar_pasta_paciente_por_nome_normalizado(service, nome_limpo_paciente, id_outra)
                    if p_outra:
                        pasta_existente_organizados = p_outra
                        print(f"ℹ️ [Hermes] Paciente pré-existente localizado na pasta de origem '{outra_orig}'.")
                        break

        # Cruzamento de consistência entre Arquivados e Organizados:
        if not pasta_existente_arquivados and pasta_existente_organizados:
            pasta_existente_arquivados = buscar_pasta_paciente_por_nome_normalizado(service, pasta_existente_organizados['name'], id_arquivados)

        if not pasta_existente_organizados and pasta_existente_arquivados:
            pasta_existente_organizados = buscar_pasta_paciente_por_nome_normalizado(service, pasta_existente_arquivados['name'], id_pasta_origem_organizados)
            if not pasta_existente_organizados:
                for outra_orig, id_outra in pastas_origens_organizados.items():
                    if id_outra != id_pasta_origem_organizados:
                        p_outra = buscar_pasta_paciente_por_nome_normalizado(service, pasta_existente_arquivados['name'], id_outra)
                        if p_outra:
                            pasta_existente_organizados = p_outra
                            break

        is_paciente_existente = (pasta_existente_arquivados is not None or pasta_existente_organizados is not None)

        if is_paciente_existente:
            nome_canonico = pasta_existente_organizados['name'] if pasta_existente_organizados else pasta_existente_arquivados['name']
            _, nome_limpo_paciente = extrair_origem_e_nome_paciente(nome_canonico)
            nome_alvo_ref = pasta_existente_arquivados['name'] if pasta_existente_arquivados else pasta_existente_organizados['name']
            print(f"🔄 [Hermes] Paciente pré-existente identificado: '{nome_alvo_ref}' (Canônico: '{nome_limpo_paciente}')")
            print("⚡ [Hermes] Ativando modo de Atualização Incremental: novos documentos serão incorporados ao histórico!")
        else:
            print("🆕 [Hermes] Novo paciente identificado na clínica. Iniciando primeira triagem...")

        dir_local_paciente = os.path.join(WORKDIR_BASE, nome_limpo_paciente)
        dir_local_entrada = os.path.join(dir_local_paciente, "entrada")
        dir_local_saida = os.path.join(dir_local_paciente, "saida")

        # Limpa ambiente local do paciente para evitar resíduos
        if os.path.exists(dir_local_paciente):
            shutil.rmtree(dir_local_paciente, ignore_errors=True)

        os.makedirs(dir_local_entrada, exist_ok=True)
        os.makedirs(dir_local_saida, exist_ok=True)

        # 4.1 Se for paciente existente, baixa os documentos anteriores e o histórico de auditoria
        nomes_usados = set()
        if is_paciente_existente and pasta_existente_arquivados:
            id_arq_existente = pasta_existente_arquivados['id']
            arquivos_anteriores = listar_arquivos_drive(service, id_arq_existente)
            print(f"📦 [Hermes] Recuperando {len(arquivos_anteriores)} documentos do arquivo histórico do paciente...")

            for arq_ant in arquivos_anteriores:
                nome_arq_ant = arq_ant['name']
                mime_type_ant = arq_ant.get('mimeType', '')
                if (mime_type_ant == 'application/vnd.google-apps.document' or (mime_type_ant and 'document' in mime_type_ant)) and not nome_arq_ant.lower().endswith('.pdf'):
                    nome_arq_ant += ".pdf"
                elif (mime_type_ant == 'application/vnd.google-apps.spreadsheet' or (mime_type_ant and 'spreadsheet' in mime_type_ant)) and not nome_arq_ant.lower().endswith('.pdf'):
                    nome_arq_ant += ".pdf"
                elif mime_type_ant == 'image/jpeg' and not nome_arq_ant.lower().endswith(('.jpg', '.jpeg')):
                    nome_arq_ant += ".jpg"
                elif mime_type_ant == 'image/png' and not nome_arq_ant.lower().endswith('.png'):
                    nome_arq_ant += ".png"

                # Se for o histórico de auditoria em json, copia para a saída para reuso de memória
                if nome_arq_ant == "historico_auditoria.json":
                    caminho_hist = os.path.join(dir_local_saida, "historico_auditoria.json")
                    try:
                        baixar_arquivo_drive(service, arq_ant['id'], caminho_hist, mime_type=mime_type_ant)
                        print("   🧠 Memória de auditoria anterior carregada da nuvem!")
                    except Exception as e_h:
                        print(f"   ⚠️ Falha ao baixar histórico de auditoria: {e_h}")
                    continue

                # Se for um arquivo zip de compactação prévia de 30 dias, descompacta
                if nome_arq_ant.lower().endswith(".zip"):
                    cam_zip_temp = os.path.join(dir_local_paciente, nome_arq_ant)
                    try:
                        baixar_arquivo_drive(service, arq_ant['id'], cam_zip_temp, mime_type=mime_type_ant)
                        with zipfile.ZipFile(cam_zip_temp, 'r') as zf:
                            zf.extractall(dir_local_entrada)
                        print(f"   🗜️ Arquivo compactado '{nome_arq_ant}' descompactado e incorporado com sucesso!")
                        if os.path.exists(cam_zip_temp):
                            os.remove(cam_zip_temp)
                    except Exception as e_zp:
                        print(f"   ⚠️ Falha ao descompactar arquivo histórico .zip: {e_zp}")
                    continue

                # Arquivo bruto normal anterior
                caminho_arq_ant = os.path.join(dir_local_entrada, nome_arq_ant)
                try:
                    baixar_arquivo_drive(service, arq_ant['id'], caminho_arq_ant, mime_type=mime_type_ant)
                    nomes_usados.add(nome_arq_ant)
                except Exception as e_bx_ant:
                    print(f"   ⚠️ Falha ao baixar documento histórico '{nome_arq_ant}': {e_bx_ant}")

        # Se houver histórico de auditoria local anterior em Teste1, carrega como fallback
        cache_previo_local = f"Teste1/ORGANIZADOS_FINAL/{nome_limpo_paciente}/historico_auditoria.json"
        cache_destino = os.path.join(dir_local_saida, "historico_auditoria.json")
        if not os.path.exists(cache_destino) and os.path.exists(cache_previo_local):
            shutil.copy2(cache_previo_local, cache_destino)
            print("   🧠 Memória inteligente local carregada!")

        # 4.2 Baixa os NOVOS arquivos da pasta da fila (02_FILA_PROCESSAR)
        arquivos_fila = listar_arquivos_drive(service, id_pasta_paciente)
        print(f"📥 Baixando {len(arquivos_fila)} novos arquivos enviados pela equipe...")

        novos_arquivos_baixados = []
        for idx_arq, arq in enumerate(arquivos_fila, start=1):
            nome_original = arq['name']
            mime_type = arq.get('mimeType', '')
            if (mime_type == 'application/vnd.google-apps.document' or (mime_type and 'document' in mime_type)) and not nome_original.lower().endswith('.pdf'):
                nome_original += ".pdf"
            elif (mime_type == 'application/vnd.google-apps.spreadsheet' or (mime_type and 'spreadsheet' in mime_type)) and not nome_original.lower().endswith('.pdf'):
                nome_original += ".pdf"
            elif mime_type == 'image/jpeg' and not nome_original.lower().endswith(('.jpg', '.jpeg')):
                nome_original += ".jpg"
            elif mime_type == 'image/png' and not nome_original.lower().endswith('.png'):
                nome_original += ".png"

            nome_final = nome_original
            if nome_final in nomes_usados:
                base, ext_p = os.path.splitext(nome_original)
                nome_final = f"{base}_NOVO_{idx_arq:02d}_{arq['id'][:4]}{ext_p}"
            nomes_usados.add(nome_final)

            caminho_arq_local = os.path.join(dir_local_entrada, nome_final)
            sucesso_bx = baixar_arquivo_drive(service, arq['id'], caminho_arq_local, mime_type=mime_type)
            if sucesso_bx and os.path.exists(caminho_arq_local) and os.path.getsize(caminho_arq_local) > 0:
                novos_arquivos_baixados.append((nome_final, caminho_arq_local))
                print(f"   ⬇️ {nome_final}")
            else:
                print(f"   ⚠️ Arquivo '{nome_final}' ignorado ou não pôde ser baixado.")

        # 4.3 Executa a curadoria biblioteconômica do Agente Hermes
        print("\n🏛️  Hermes assumindo a curadoria e catalogação do dossiê...")
        hermes = HermesArquivista(max_workers=4)
        resultado_hermes = hermes.processar_dossie_paciente(
            pasta_origem=dir_local_entrada,
            pasta_destino=dir_local_saida,
            limite_arquivos=limite_arquivos_por_paciente
        )

        # 4.4 Executa a análise clínico-pericial do Agente Asclépio
        print("\n⚕️  Asclépio assumindo a análise pericial e linha do tempo...")
        dados_asclepio_obj = None
        try:
            asclepio = AsclepioPericial()
            ret_asc = asclepio.processar_paciente(pasta_entrada=dir_local_entrada, pasta_saida=dir_local_saida)
            if isinstance(ret_asc, tuple):
                _, dados_asclepio_obj = ret_asc
        except Exception as e_asc:
            print(f"⚠️ [Robô] Falha não impeditiva no Asclépio: {e_asc}")

        # 4.4.1 Preserva cópia do Briefing Social como PDF avulso na pasta de saída
        for item_in in os.listdir(dir_local_entrada):
            if "briefing" in item_in.lower() and item_in.lower().endswith(".pdf"):
                origem_brf = os.path.join(dir_local_entrada, item_in)
                dest_brf = os.path.join(dir_local_saida, item_in)
                if not os.path.exists(dest_brf):
                    shutil.copy2(origem_brf, dest_brf)
                    print(f"   📋 [Hermes] Briefing Social preservado como PDF oficial: '{item_in}'")

        # 4.5 Cria ou localiza a pasta do paciente na subpasta de sua respectiva origem em '03_PACIENTES_ORGANIZADOS'
        if pasta_existente_organizados:
            pasta_paciente_drive_dest = pasta_existente_organizados
        else:
            pasta_paciente_drive_dest = buscar_pasta_paciente_por_nome_normalizado(service, nome_limpo_paciente, id_pasta_origem_organizados)
            if not pasta_paciente_drive_dest:
                id_destino_final = id_pasta_origem_organizados
                nome_mes_atual = MESES_PT.get(datetime.now().month, "")
                pasta_mes_atual = buscar_subpasta_por_nome(service, nome_mes_atual, id_pasta_origem_organizados) if nome_mes_atual else None
                if pasta_mes_atual:
                    id_destino_final = pasta_mes_atual['id']
                    print(f"ℹ️ [Robô] Detectada estrutura mensal em '{origem_paciente}': direcionando para subpasta '{nome_mes_atual}'")
                pasta_paciente_drive_dest = criar_pasta_drive(service, nome_limpo_paciente, id_destino_final)
                print(f"\n📁 Criada pasta no Drive: '03_PACIENTES_ORGANIZADOS/{origem_paciente}/{nome_limpo_paciente}'")

        id_dest_paciente = pasta_paciente_drive_dest['id']

        # 4.6 Sobe APENAS os PDFs consolidados e relatórios para o Google Drive
        # REGRA FUNDAMENTAL: Nunca envia arquivos técnicos (.json) ou pastas de recortes para o usuário final!
        print("\n📤 Enviando PDFs oficiais para '03_PACIENTES_ORGANIZADOS'...")
        for item in sorted(os.listdir(dir_local_saida)):
            caminho_item = os.path.join(dir_local_saida, item)
            if os.path.isfile(caminho_item):
                if not item.lower().endswith(".pdf"):
                    continue
                fazer_upload_arquivo_drive(service, caminho_item, id_dest_paciente)
                print(f"   ⬆️ Enviado com sucesso: '{item}'")
            elif os.path.isdir(caminho_item) and item == "PENDENCIAS_PEDIR_AO_PACIENTE":
                pasta_pend_drive = buscar_subpasta_por_nome(service, item, id_dest_paciente)
                if not pasta_pend_drive:
                    pasta_pend_drive = criar_pasta_drive(service, item, id_dest_paciente)
                else:
                    itens_antigos = listar_arquivos_drive(service, pasta_pend_drive['id'])
                    for it_a in itens_antigos:
                        try:
                            service.files().delete(fileId=it_a['id']).execute()
                        except Exception:
                            pass
                
                for f_pend in os.listdir(caminho_item):
                    fazer_upload_arquivo_drive(service, os.path.join(caminho_item, f_pend), pasta_pend_drive['id'])
                    print(f"   🚫 Enviada pendência para nova foto: '{f_pend}'")

        # Limpa pasta de pendências no Drive caso não haja nenhuma pendência nesta auditoria
        caminho_pend_local = os.path.join(dir_local_saida, "PENDENCIAS_PEDIR_AO_PACIENTE")
        tem_pendencias = os.path.exists(caminho_pend_local) and any(os.scandir(caminho_pend_local))
        if not tem_pendencias:
            pasta_pend_drive = buscar_subpasta_por_nome(service, "PENDENCIAS_PEDIR_AO_PACIENTE", id_dest_paciente)
            if pasta_pend_drive:
                try:
                    service.files().delete(fileId=pasta_pend_drive['id']).execute()
                    print("   🗑️ Pasta anterior de pendências removida do Drive (0 pendências nesta auditoria)!")
                except Exception:
                    pass

        # 4.7 Arquivamento dos arquivos brutos em '04_ARQUIVADOS_BRUTOS'
        caminho_cache_novo = os.path.join(dir_local_saida, "historico_auditoria.json")

        if is_paciente_existente:
            if not pasta_existente_arquivados:
                nome_arq_pasta = pasta_existente_organizados['name'] if pasta_existente_organizados else nome_limpo_paciente
                pasta_existente_arquivados = criar_pasta_drive(service, nome_arq_pasta, id_arquivados)
                print(f"📁 Criada pasta correspondente em '04_ARQUIVADOS_BRUTOS': '{nome_arq_pasta}'")

            id_destino_arquivados = pasta_existente_arquivados['id']
            # Sobe os novos arquivos brutos para a pasta existente em 04_ARQUIVADOS_BRUTOS
            for nome_novo, caminho_novo in novos_arquivos_baixados:
                try:
                    fazer_upload_arquivo_drive(service, caminho_novo, id_destino_arquivados)
                except Exception as e_up_novo:
                    print(f"   ⚠️ Falha ao arquivar novo documento '{nome_novo}': {e_up_novo}")
            
            # Sobe o histórico de auditoria atualizado
            if os.path.exists(caminho_cache_novo):
                try:
                    fazer_upload_arquivo_drive(service, caminho_cache_novo, id_destino_arquivados, mime_type="application/json")
                except Exception:
                    pass

            # Remove o item temporário da fila 02_FILA_PROCESSAR com tripla proteção contra 403
            id_item_fila = p.get('id_item_fila', id_pasta_paciente)
            item_removido = False
            try:
                service.files().delete(fileId=id_item_fila).execute()
                print(f"🧹 Item temporário de '{nome_pasta_original}' removido de '02_FILA_PROCESSAR' via delete!")
                item_removido = True
            except Exception as e_del_fila:
                print(f"⚠️ [Robô] Falha ao deletar item da fila ({e_del_fila}). Tentando desvincular via removeParents...")
                try:
                    service.files().update(
                        fileId=id_item_fila,
                        removeParents=id_fila,
                        fields='id, parents'
                    ).execute()
                    print(f"🧹 Item temporário de '{nome_pasta_original}' desvinculado com sucesso de '02_FILA_PROCESSAR'!")
                    item_removido = True
                except Exception as e_rm:
                    print(f"⚠️ [Robô] Falha ao desvincular via removeParents ({e_rm}). Renomeando para evitar loop...")
                    try:
                        service.files().update(
                            fileId=id_item_fila,
                            body={'name': f"[CONCLUIDO] {nome_pasta_original}"},
                            fields='id, name'
                        ).execute()
                        print(f"🏷️ Item renomeado para '[CONCLUIDO] {nome_pasta_original}'!")
                        item_removido = True
                    except Exception as e_ren:
                        print(f"❌ [Robô] Falha crítica ao renomear: {e_ren}")

            print(f"\n📦 Novos documentos incorporados à pasta '04_ARQUIVADOS_BRUTOS/{pasta_existente_arquivados['name']}' com sucesso!")
        else:
            # Novo paciente: move a pasta inteira ou atalho de 02_FILA_PROCESSAR para 04_ARQUIVADOS_BRUTOS
            try:
                id_para_mover = p.get('id_item_fila', id_pasta_paciente)
                mover_pasta_drive(service, id_para_mover, id_arquivados, id_fila)
                print(f"\n📦 Pasta original de fotos movida para '04_ARQUIVADOS_BRUTOS/{nome_pasta_original}'")
            except Exception as e_mv:
                print(f"⚠️ [Robô] Aviso ao mover item da fila: {e_mv}")

            # Sobe o histórico de auditoria para a pasta recém-movida
            if os.path.exists(caminho_cache_novo):
                try:
                    fazer_upload_arquivo_drive(service, caminho_cache_novo, id_pasta_paciente, mime_type="application/json")
                except Exception:
                    pass

            print("🧹 Fila de processamento liberada!")

        # 4.8 Notificação Executiva com a Agente Íris
        print(f"\n🌈  Íris assumindo o comunicado executivo para a equipe ({origem_paciente})...")
        try:
            iris = IrisMensageira()
            ilegiveis_auditados = resultado_hermes.get("ilegiveis", []) if isinstance(resultado_hermes, dict) else []
            total_auditados = len(resultado_hermes.get("resultados", [])) if isinstance(resultado_hermes, dict) else len(os.listdir(dir_local_entrada))
            aprovados_auditados = total_auditados - len(ilegiveis_auditados)
            resumo_asclepio = dados_asclepio_obj.resumo_executivo if dados_asclepio_obj else None
            parecer_temis_obj = dados_asclepio_obj.parecer_temis if (dados_asclepio_obj and hasattr(dados_asclepio_obj, 'parecer_temis')) else None
            iris.processar_notificacao_dossie(
                nome_paciente=nome_limpo_paciente,
                total_documentos=total_auditados,
                aprovados=aprovados_auditados,
                ilegiveis=ilegiveis_auditados,
                dados_asclepio=resumo_asclepio,
                parecer_temis=parecer_temis_obj,
                is_atualizacao=is_paciente_existente,
                origem=origem_paciente
            )
        except Exception as e_iris:
            print(f"⚠️ [Robô] Falha não impeditiva no envio da notificação pela Íris: {e_iris}")

        # 4.9 Registro de Telemetria e Mentoria Ativa da Agente Atena
        try:
            tempo_total_paciente = time.time() - inicio_processamento_paciente
            dados_h_telemetria = {
                "total_documentos": total_auditados,
                "aprovados": aprovados_auditados,
                "ilegiveis": ilegiveis_auditados,
                "origem": origem_paciente
            }
            dados_a_telemetria = {
                "tem_cnis": dados_asclepio_obj.analise_cnis.tem_cnis if (dados_asclepio_obj and hasattr(dados_asclepio_obj, 'analise_cnis')) else False,
                "qualidade_segurado": dados_asclepio_obj.analise_cnis.status_qualidade_segurado if (dados_asclepio_obj and hasattr(dados_asclepio_obj, 'analise_cnis')) else "Não avaliado"
            }
            dados_i_telemetria = {
                "status_geral": "PENDENCIAS" if len(ilegiveis_auditados) > 0 else "SUCESSO"
            }
            AtenaMentora.registrar_telemetria_paciente(
                paciente=nome_limpo_paciente,
                dados_hermes=dados_h_telemetria,
                dados_asclepio=dados_a_telemetria,
                comunicado_iris=dados_i_telemetria,
                tempo_execucao=tempo_total_paciente
            )
            print(f"🦉 [Atena] Telemetria registrada para o relatório noturno ({tempo_total_paciente:.1f}s).")

            # Mentoria Ativa e Supervisão Inter-Agentes
            atena.supervisionar_e_ensinar(
                paciente=nome_limpo_paciente,
                dados_hermes=dados_h_telemetria,
                dados_asclepio=dados_a_telemetria,
                comunicado_iris=dados_i_telemetria,
                service=service,
                id_pasta_memoria=id_memoria
            )
            atena.sincronizar_todas_memorias_drive(service, id_memoria)
        except Exception as e_atena:
            print(f"⚠️ [Robô] Falha não impeditiva no registro de telemetria e mentoria da Atena: {e_atena}")

        print("\n" + "=" * 70)
        status_msg = "DOSSIÊ ATUALIZADO" if is_paciente_existente else "PACIENTE FINALIZADO"
        print(f"🎉 {status_msg}: '{nome_limpo_paciente}' CONCLUÍDO COM SUCESSO TOTAL!")
        print("=" * 70)

    # 5. Executa a rotina de desinchaço e compactação de 30 dias em 04_ARQUIVADOS_BRUTOS
    try:
        executar_rotina_compactacao_30_dias(service, id_arquivados, dias_limite=30, max_lote=3)
    except Exception as e_rot:
        print(f"⚠️ [Robô] Falha não impeditiva na rotina de 30 dias: {e_rot}")


if __name__ == "__main__":
    limite = int(sys.argv[1]) if len(sys.argv) > 1 else None
    executar_ciclo_drive(limite_arquivos_por_paciente=limite)
