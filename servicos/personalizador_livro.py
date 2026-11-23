#!/usr/bin/env python3
"""
📕 MÓDULO DE PERSONALIZAÇÃO & SOCIAL DRM DE LIVROS (DR. CLEVERSON REDIVO - CSOAM)
Aplica em cada página do livro em PDF:
1. Cabeçalho superior em vermelho com o nome e CPF do paciente/comprador.
2. Marca d'água oficial do 'Selo de Uso Exclusivo e Restrito' com transparência elegante.
"""

import os
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Dict, List, Any, Optional
import pymupdf
from PIL import Image

DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CSOAM_ROOT = os.path.abspath(os.path.join(DIR_ATUAL, ".."))
RECURSOS_LIVROS = os.path.join(CSOAM_ROOT, "recursos", "livros")
COMUNICACAO_LIVROS = "/home/augusta/Documents/Comunicação/livros"

def obter_caminhos_recursos():
    """Localiza a matriz PDF e o selo em qualquer ambiente (local, container Docker ou Cloud Run)."""
    pastas_candidatas = [
        RECURSOS_LIVROS,
        os.path.join(CSOAM_ROOT, "recursos"),
        "/app/recursos/livros",
        "/app/recursos",
        COMUNICACAO_LIVROS,
        os.path.join(COMUNICACAO_LIVROS, "livros"),
        DIR_ATUAL,
        CSOAM_ROOT
    ]
    pdf_encontrado = None
    selo_encontrado = None
    for pasta in pastas_candidatas:
        if not os.path.exists(pasta):
            continue
        p_pdf = os.path.join(pasta, "MINHA_PERICIA_DO_INSS_A4_GRAFICA_SANGRIA_3MM.pdf")
        if os.path.exists(p_pdf) and not pdf_encontrado:
            pdf_encontrado = p_pdf
        p_selo = os.path.join(pasta, "Selo de Uso Exclusivo e Restrito.png")
        if os.path.exists(p_selo) and not selo_encontrado:
            selo_encontrado = p_selo
        if not pdf_encontrado:
            for f in os.listdir(pasta):
                if f.lower().endswith(".pdf") and not f.startswith("MINHA_PERICIA_DO_INSS_") and not f.startswith("PREVIA_"):
                    candidato = os.path.join(pasta, f)
                    if os.path.getsize(candidato) > 1024 * 1024:
                        pdf_encontrado = candidato
                        break

    return pdf_encontrado, selo_encontrado

PDF_MATRIZ_INIT, SELO_IMG_INIT = obter_caminhos_recursos()
PDF_MATRIZ = PDF_MATRIZ_INIT or os.path.join(RECURSOS_LIVROS, "MINHA_PERICIA_DO_INSS_A4_GRAFICA_SANGRIA_3MM.pdf")
SELO_IMG = SELO_IMG_INIT or os.path.join(RECURSOS_LIVROS, "Selo de Uso Exclusivo e Restrito.png")
EXCEL_PATH = os.path.join(COMUNICACAO_LIVROS if os.path.exists(COMUNICACAO_LIVROS) else RECURSOS_LIVROS, "CTTS DOS PACIENTES (2).xlsx")

if os.path.exists(COMUNICACAO_LIVROS):
    OUTPUT_DIR = os.path.join(COMUNICACAO_LIVROS, "livros_personalizados")
else:
    OUTPUT_DIR = "/tmp/livros_personalizados"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def mascarar_cpf(cpf_raw: str) -> str:
    """
    Garante que o CPF NUNCA seja exibido completo (conforme LGPD e determinação do Dr. Cleverson).
    Formata com asteriscos, ex: ***.588.978-00 ou ***.***.588-66.
    """
    if not cpf_raw:
        return ""
    s = str(cpf_raw).strip()
    if "*" in s:
        return s
    digitos = re.sub(r"\D", "", s)
    if len(digitos) == 11:
        # Mascara os 3 primeiros dígitos por padrão
        return f"***.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    elif len(digitos) > 4:
        return f"***.***.{digitos[-5:-2]}-{digitos[-2:]}"
    return s

def limpar_nome_paciente(nome_raw: str) -> str:
    """Limpa anotações entre parênteses do nome (ex: '(fechado pela esposa Cleonice)')."""
    nome_limpo = re.sub(r"\(.*?\)", "", str(nome_raw)).strip()
    return " ".join(nome_limpo.split())

def carregar_pacientes_excel(caminho_excel: str, aba_especifica: Optional[str] = None) -> List[Dict[str, Any]]:
    """Lê todas as abas (SET, OUT, NOV) do arquivo .xlsx com CPF mascarado nativo."""
    with zipfile.ZipFile(caminho_excel) as z:
        strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            with z.open("xl/sharedStrings.xml") as f:
                tree = ET.parse(f)
                strings = [elem.text for elem in tree.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")]

        sheets_map = {}
        if "xl/workbook.xml" in z.namelist():
            with z.open("xl/workbook.xml") as f:
                tree = ET.parse(f)
                for sheet in tree.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet"):
                    name = sheet.attrib.get("name")
                    r_id = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
                    sheets_map[r_id] = name

        rels_map = {}
        if "xl/_rels/workbook.xml.rels" in z.namelist():
            with z.open("xl/_rels/workbook.xml.rels") as f:
                tree = ET.parse(f)
                for rel in tree.iter("{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"):
                    rels_map[rel.attrib.get("Id")] = rel.attrib.get("Target")

        pacientes = []
        for r_id, name in sheets_map.items():
            if aba_especifica and name.upper() != aba_especifica.upper():
                continue
            target = rels_map.get(r_id)
            if not target:
                continue
            sheet_file = "xl/" + target if not target.startswith("xl/") else target
            if sheet_file not in z.namelist():
                continue

            with z.open(sheet_file) as f:
                sheet_tree = ET.parse(f)
                for r in sheet_tree.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
                    row = []
                    for c in r.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
                        v = c.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
                        if v is not None and v.text:
                            if c.attrib.get("t") == "s":
                                idx = int(v.text)
                                row.append(strings[idx] if idx < len(strings) else "")
                            else:
                                row.append(v.text)
                        else:
                            t = c.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}is/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                            row.append(t.text if t is not None else "")

                    if not row or not row[0] or str(row[0]).strip().upper() == "NOME":
                        continue

                    nome_original = str(row[0]).strip()
                    nome_formatado = limpar_nome_paciente(nome_original)

                    # Localiza a coluna com CPF mascarado (contém '*')
                    cpf_mascarado = ""
                    for cell in row[1:]:
                        if "*" in str(cell):
                            cpf_mascarado = str(cell).strip()
                            break
                    if not cpf_mascarado and len(row) > 1:
                        cpf_mascarado = mascarar_cpf(row[1])

                    pacientes.append({
                        "nome": nome_formatado,
                        "nome_original": nome_original,
                        "cpf": cpf_mascarado,
                        "aba": name
                    })

    return pacientes

def preparar_selo_transparente(selo_original: str, opacidade: float = 0.18) -> Optional[str]:
    """Cria uma cópia temporária do selo com a opacidade ideal para marca d'água de fundo."""
    if not selo_original or not os.path.exists(selo_original):
        print(f"⚠️ [Personalizador] Selo original '{selo_original}' não encontrado. Prosseguindo sem marca d'água de selo.")
        return None
    caminho_faded = os.path.join(OUTPUT_DIR, f"_temp_selo_faded_{int(opacidade*100)}.png")
    if os.path.exists(caminho_faded):
        return caminho_faded
    try:
        im = Image.open(selo_original).convert("RGBA")
        r, g, b, a = im.split()
        a = a.point(lambda p: int(p * opacidade))
        im.putalpha(a)
        im.save(caminho_faded)
        return caminho_faded
    except Exception as e:
        print(f"⚠️ [Personalizador] Erro ao preparar selo transparente: {e}")
        return None

def personalizar_livro(pdf_origem: str, nome_paciente: str, cpf_paciente: str, selo_faded_path: str = None, caminho_saida: str = None, incluir_selo: bool = True):
    """Aplica o carimbo anti-pirataria e marca d'água em todas as páginas do PDF com CPF MASCARADO."""
    doc = pymupdf.open(pdf_origem)
    
    cpf_seguro = mascarar_cpf(cpf_paciente)
    texto_topo = f"EXEMPLAR LICENCIADO EXCLUSIVAMENTE PARA: {nome_paciente.upper()} • CPF: {cpf_seguro}"
    
    # Cor vermelha sóbria e visível (RGB)
    cor_vermelha = (0.85, 0.08, 0.08)
    font_size = 8.5
    
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        rect = page.rect
        
        # 0. Remove qualquer marca d'água anterior embutida na matriz (como o selo circular do Orienta)
        for img_info in page.get_images():
            xref = img_info[0]
            if img_info[2] == 540 and img_info[3] == 540:
                page.delete_image(xref)
        
        # 1. Cabeçalho Vermelho no Topo
        largura_texto = pymupdf.get_text_length(texto_topo, fontname="helv", fontsize=font_size)
        x_topo = max(15, (rect.width - largura_texto) / 2)
        y_topo = 22 # margem superior ideal acima da logo/cabeçalho
        page.insert_text((x_topo, y_topo), texto_topo, fontname="helv", fontsize=font_size, color=cor_vermelha)
        
        # 2. Selo de Marca d'água no Fundo / Centro (se habilitado)
        if incluir_selo and selo_faded_path and os.path.exists(selo_faded_path):
            selo_w = 260
            selo_h = 390
            selo_x = (rect.width - selo_w) / 2
            selo_y = (rect.height - selo_h) / 2 + 25
            selo_rect = pymupdf.Rect(selo_x, selo_y, selo_x + selo_w, selo_y + selo_h)
            page.insert_image(selo_rect, filename=selo_faded_path, keep_proportion=True, overlay=True)

    # Salva com compressão para manter o arquivo leve
    doc.save(caminho_saida, garbage=4, deflate=True)
    doc.close()
    return caminho_saida

def gerar_previa_imagem(caminho_pdf: str, caminho_imagem: str):
    """Gera uma imagem de pré-visualização (DPI 150) da primeira página para conferência rápida."""
    doc = pymupdf.open(caminho_pdf)
    pix = doc[0].get_pixmap(dpi=150)
    pix.save(caminho_imagem)
    doc.close()

def personalizar_livro_individual(nome: str, cpf: str, caminho_saida: str = None, opacidade_selo: float = 0.18, gerar_previa: bool = True) -> Dict[str, str]:
    """Personaliza um livro para um paciente específico sob demanda com CPF mascarado."""
    nome_limpo = re.sub(r"[^\w\s-]", "", nome).strip().replace(" ", "_")
    if not caminho_saida:
        caminho_saida = os.path.join(OUTPUT_DIR, f"MINHA_PERICIA_DO_INSS_{nome_limpo}.pdf")
    
    pdf_matriz, selo_img = obter_caminhos_recursos()
    if not pdf_matriz or not os.path.exists(pdf_matriz):
        raise FileNotFoundError(f"Matriz do livro em PDF não encontrada nos diretórios do sistema (buscado em /app/recursos/livros): '{pdf_matriz}'")

    selo_faded = preparar_selo_transparente(selo_img, opacidade=opacidade_selo) if selo_img else None
    personalizar_livro(pdf_matriz, nome, mascarar_cpf(cpf), selo_faded, caminho_saida, incluir_selo=True)
    
    previa_out = os.path.join(OUTPUT_DIR, f"PREVIA_{nome_limpo}.png")
    if gerar_previa:
        try:
            gerar_previa_imagem(caminho_saida, previa_out)
        except Exception as e_prev:
            print(f"⚠️ [Personalizador] Aviso ao gerar prévia: {e_prev}")
            previa_out = None
    
    return {
        "nome": nome,
        "cpf": mascarar_cpf(cpf),
        "pdf": caminho_saida,
        "preview": previa_out if gerar_previa else None
    }

def processar_lote_pacientes(quantidade: int = None, opacidade_selo: float = 0.18, aba: Optional[str] = None):
    """Processa a lista de pacientes da planilha e gera os PDFs carimbados oficiais com CPF mascarado."""
    pacientes = carregar_pacientes_excel(EXCEL_PATH, aba_especifica=aba)
    if quantidade:
        pacientes = pacientes[:quantidade]
    
    selo_faded = preparar_selo_transparente(SELO_IMG, opacidade=opacidade_selo)
    
    resultados = []
    origem_desc = f"da aba '{aba}'" if aba else "de todas as abas (SET, OUT, NOV)"
    print(f"\n📚 Processando {len(pacientes)} paciente(s) {origem_desc} do livro do Dr. Cleverson...")
    for idx, p in enumerate(pacientes, 1):
        nome_arquivo = re.sub(r"[^\w\s-]", "", p["nome"]).strip().replace(" ", "_")
        pdf_out = os.path.join(OUTPUT_DIR, f"MINHA_PERICIA_DO_INSS_{nome_arquivo}.pdf")
        png_out = os.path.join(OUTPUT_DIR, f"PREVIA_{nome_arquivo}.png")
        
        personalizar_livro(PDF_MATRIZ, p["nome"], p["cpf"], selo_faded, pdf_out, incluir_selo=True)
        gerar_previa_imagem(pdf_out, png_out)
        
        resultados.append({
            "idx": idx,
            "nome": p["nome"],
            "cpf": p["cpf"],
            "aba": p.get("aba", ""),
            "pdf": pdf_out,
            "preview": png_out
        })
        print(f"  [{idx:02d}/{len(pacientes):02d}] ✅ [{p.get('aba')}] {p['nome']} (CPF: {p['cpf']}) -> {os.path.basename(pdf_out)}")
    
    return resultados

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Módulo Oficial de Personalização de Livros - Dr. Cleverson Redivo")
    parser.add_argument("--nome", help="Nome do paciente para personalização individual")
    parser.add_argument("--cpf", help="CPF do paciente para personalização individual")
    parser.add_argument("--aba", help="Aba específica da planilha a processar (ex: NOV, SET, OUT ou todas)")
    parser.add_argument("--lote", type=int, help="Quantidade máxima de pacientes da planilha a processar")
    args = parser.parse_args()

    print("================================================================================")
    print("📕 MOTOR OFICIAL DE PERSONALIZAÇÃO & SOCIAL DRM (DR. CLEVERSON REDIVO - CSOAM)")
    print("================================================================================")

    if args.nome and args.cpf:
        print(f"🚀 Personalizando sob demanda para: {args.nome} (CPF: {args.cpf})...")
        res = personalizar_livro_individual(args.nome, args.cpf)
        print(f"🎉 Livro gerado com sucesso: {res['pdf']}")
        if res.get("preview"):
            print(f"🖼️ Prévia gerada: {res['preview']}")
    else:
        aba_alvo = args.aba if args.aba and args.aba.upper() != "TODAS" else None
        res = processar_lote_pacientes(quantidade=args.lote, opacidade_selo=0.18, aba=aba_alvo)
        print(f"\n🎉 Todos os {len(res)} livros foram gerados com sucesso com CPF MASCARADO (LGPD)! Com proteção anti-pirataria.")
        print(f"📁 Pasta de destino: {OUTPUT_DIR}")

