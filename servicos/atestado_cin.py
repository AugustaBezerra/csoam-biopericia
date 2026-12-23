"""
Serviço de extração de dados de laudos médicos e preenchimento automático
do Atestado Médico para Inclusão de CID na Carteira de Identidade Nacional (CIN).
"""

import json
import os
import re
import textwrap
from typing import Any, Dict, List, Optional

import pymupdf
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
TEMPLATE_PATH = os.path.join(PROJECT_ROOT, "recursos", "form_rg_pcd.pdf")
FONT_PATH = os.path.join(PROJECT_ROOT, "recursos", "fontes", "Caveat.ttf")


def extrair_texto_pdf(pdf_bytes: bytes) -> str:
    """Extrai todo o texto de um PDF usando PyMuPDF."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    partes = [page.get_text("text") for page in doc]
    return "\n".join(partes).strip()


def _extrair_com_regex(texto: str) -> Dict[str, Any]:
    """Fallback determinístico por regex caso a API Gemini não esteja disponível."""
    def buscar(padrao: str) -> str:
        m = re.search(padrao, texto, re.IGNORECASE | re.MULTILINE)
        return m.group(1).strip() if m else ""

    nome = buscar(r"Nome:\s*([^\n]+)")
    cpf = buscar(r"CPF:\s*([\d.\-]+)")
    nasc = buscar(r"Data de nascimento:\s*(\d{2}/\d{2}/\d{4})")
    crm = buscar(r"(CRM/[A-Z]{2}\s*\d+)")
    data_doc = buscar(r"Data:\s*(\d{2}/\d{2}/\d{4})")

    cids = re.findall(r"\b([A-Z]\d{2}(?:\.\d{1,2})?)\b", texto)
    cids_unicos: List[str] = []
    for c in cids:
        if c not in cids_unicos:
            cids_unicos.append(c)

    tipo = "fisica" if re.search(r"Defici[eê]ncia\s+F[ií]sica", texto, re.I) else "nenhuma"
    if re.search(r"Autismo|TEA", texto, re.I):
        tipo = "autismo"
    elif re.search(r"Defici[eê]ncia\s+Auditiva", texto, re.I):
        tipo = "auditiva"
    elif re.search(r"Defici[eê]ncia\s+Intelectual", texto, re.I):
        tipo = "intelectual"
    elif re.search(r"Defici[eê]ncia\s+Visual", texto, re.I):
        tipo = "visual"

    medico = buscar(r"(Dr\.?\s+[^\n—]+)")
    endereco = buscar(r"(Av[^\n]+CEP\s*[\d\-]+)")

    return {
        "nome": nome.upper(),
        "data_nascimento": nasc,
        "rg_uf": "",
        "cpf": cpf,
        "tipo_deficiencia": tipo,
        "cids_deficiencia": ", ".join(cids_unicos[:4]) if tipo != "nenhuma" else "",
        "cids_condicao_saude": cids_unicos[:4] if tipo == "nenhuma" else [],
        "breve_relato": buscar(r"Descri[çc][ãa]o cl[ií]nica:\s*([^\n]+(?:\n[^\n]+)?)")[:380],
        "nome_medico": medico,
        "crm_uf": crm,
        "endereco_profissional": endereco,
        "fone": "",
        "local_data": f"Manaus/AM, {data_doc}" if data_doc else "",
    }


def extrair_dados_laudo(pdf_bytes: bytes) -> Dict[str, Any]:
    """Extrai os dados estruturados do laudo médico usando Gemini (com suporte a PDF escaneado e fallback regex)."""
    texto = extrair_texto_pdf(pdf_bytes)
    use_vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() == "true"
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    if not use_vertex and not api_key:
        if not texto:
            raise ValueError("PDF sem texto selecionável e credenciais Gemini/Vertex AI não configuradas.")
        return _extrair_com_regex(texto)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client() if use_vertex else genai.Client(api_key=api_key)
        instrucao = """
Você é um assistente médico administrativo. Extraia os dados do laudo médico para preencher o formulário oficial "ATESTADO MÉDICO PARA INCLUSÃO DE CID NA CARTEIRA DE IDENTIDADE NACIONAL".

Retorne APENAS um JSON válido com exatamente estas chaves:
- "nome": string (nome completo do paciente em MAIÚSCULAS)
- "data_nascimento": string (formato DD/MM/AAAA)
- "rg_uf": string (se constar no texto, senão "")
- "cpf": string (formato 000.000.000-00)
- "tipo_deficiencia": string, uma entre: "fisica", "auditiva", "intelectual", "visual", "autismo", "nenhuma"
- "cids_deficiencia": string (ex: "M22.4, M17.9" — máximo 4 CIDs se tipo_deficiencia != "nenhuma", senão "")
- "cids_condicao_saude": lista de strings (máximo 4 CIDs, apenas se tipo_deficiencia == "nenhuma", senão [])
- "breve_relato": string (resumo clínico objetivo da deficiência ou condição de saúde e limitações, máximo 360 caracteres, em português formal)
- "nome_medico": string (ex: "Dr. Cleverson Redivo")
- "crm_uf": string (ex: "CRM/AM 5749")
- "endereco_profissional": string (endereço completo do consultório/clínica se constar)
- "fone": string (telefone se constar, senão "")
- "local_data": string (ex: "Manaus/AM, 15/12/2026")
"""
        if texto:
            contents = f"{instrucao}\n\nLAUDO MÉDICO:\n{texto}"
        else:
            contents = [
                types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
                instrucao,
            ]

        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
        )
        raw = (resp.text or "").strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE)
        return json.loads(raw)
    except Exception:
        if texto:
            return _extrair_com_regex(texto)
        raise


def preencher_formulario_cin(dados: Dict[str, Any], template_path: Optional[str] = None) -> bytes:
    """Preenche o PDF oficial da Polícia Civil mantendo o layout 100% intacto."""
    caminho = template_path or TEMPLATE_PATH
    if not os.path.exists(caminho):
        raise FileNotFoundError(f"Modelo de formulário não encontrado em: {caminho}")

    doc = pymupdf.open(caminho)
    page = doc[0]
    cor = (0.05, 0.08, 0.22)  # Azul caneta escuro natural
    if os.path.exists(FONT_PATH):
        font = "cursiva"
        page.insert_font(fontname=font, fontfile=FONT_PATH)
        font_obj = pymupdf.Font(fontfile=FONT_PATH)
        medir = lambda txt, sz: font_obj.text_length(txt, fontsize=sz)
    else:
        font = "helv"
        medir = lambda txt, sz: pymupdf.get_text_length(txt, fontname=font, fontsize=sz)

    def escrever(x: float, y: float, texto: str, size: float = 14.0):
        if texto:
            page.insert_text((x, y), str(texto).strip(), fontsize=size, fontname=font, color=cor)

    # 1. Identificação da Pessoa
    escrever(30, 202, dados.get("nome", "").upper(), 14.0)
    escrever(404, 202, dados.get("data_nascimento", ""), 14.0)
    escrever(30, 231, dados.get("rg_uf", ""), 14.0)
    escrever(296, 231, dados.get("cpf", ""), 14.0)

    # 2. Informações Médicas - Seção 1 (Deficiências)
    mapa_deficiencia = {
        "fisica": (40, 294, 297.0),
        "auditiva": (40, 322, 324.5),
        "intelectual": (40, 349, 352.0),
        "visual": (40, 378, 380.5),
        "autismo": (40, 406, 408.5),
    }
    tipo = (dados.get("tipo_deficiencia") or "nenhuma").lower()
    if tipo in mapa_deficiencia:
        cx, cy, cid_y = mapa_deficiencia[tipo]
        escrever(cx, cy, "X", 14.5)
        escrever(114, cid_y, dados.get("cids_deficiencia", ""), 14.0)

    # Seção 2 (Condição particular de saúde)
    cids_saude = dados.get("cids_condicao_saude") or []
    ys_saude = [448.5, 460.5, 472.7, 484.7]
    for idx, cid in enumerate(cids_saude[:4]):
        escrever(83, ys_saude[idx], cid, 13.0)

    # Seção 3 (Breve relato - 5 linhas individuais alinhadas às pautas e justificadas)
    relato = " ".join((dados.get("breve_relato") or "").split())
    if relato:
        x0, x1, size_relato = 30.0, 565.0, 13.5
        largura_max = x1 - x0
        palavras = relato.split(" ")
        linhas_relato: List[List[str]] = []
        atual: List[str] = []
        for p in palavras:
            teste = " ".join(atual + [p])
            if atual and medir(teste, size_relato) > largura_max:
                linhas_relato.append(atual)
                atual = [p]
            else:
                atual.append(p)
        if atual:
            linhas_relato.append(atual)

        linhas_relato = linhas_relato[:5]
        for idx, words in enumerate(linhas_relato):
            y_linha = 520.5 + idx * 11.5
            eh_ultima = idx == len(linhas_relato) - 1
            if eh_ultima or len(words) <= 1:
                escrever(x0, y_linha, " ".join(words), size_relato)
            else:
                soma_palavras = sum(medir(w, size_relato) for w in words)
                espaco = (largura_max - soma_palavras) / (len(words) - 1)
                x_cur = x0
                for w in words:
                    escrever(x_cur, y_linha, w, size_relato)
                    x_cur += medir(w, size_relato) + espaco

    # 3. Identificação do Médico
    escrever(30, 643, dados.get("nome_medico", ""), 14.0)
    escrever(404, 643, dados.get("crm_uf", ""), 14.0)
    escrever(30, 671, dados.get("endereco_profissional", ""), 12.5)
    escrever(404, 671, dados.get("fone", ""), 14.0)
    escrever(30, 700, dados.get("local_data", ""), 14.0)

    return doc.tobytes()
