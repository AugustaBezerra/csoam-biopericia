#!/usr/bin/env python3
"""
🪶 THOTH — ESCRIBA RIGOROSO E PERITO EM OCR EM NUVEM (CSOAM)
Agente de Inteligência Artificial para extração literal e cirúrgica de textos,
carimbos, números de CRM, datas, CIDs e gatilhos documentais via Google Cloud Vision API.
"""

import os
import sys
import re
import io
import time
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from PIL import Image, ImageOps
import pymupdf

from google.cloud import vision
import google.auth

# Regex de CIDs válidos (CID-10: Letra maiúscula + 2 dígitos + ponto opcional + 1 ou 2 dígitos)
REGEX_CID = re.compile(r'\b([A-Z]\d{2}(?:\.\d{1,2})?)\b')

# Regex de CRM (ex: CRM 123456/SP, CRM-AM 4521, CRM: 98765)
REGEX_CRM = re.compile(
    r'\b(?:CRM|CRO|CREFITO|RMS)[/\s.:-]*([A-Z]{2})?[\s.:-]*(\d{3,7})(?:[/\s.-]*([A-Z]{2}))?\b',
    re.IGNORECASE
)

# Regex de Datas no padrão brasileiro
REGEX_DATA_NUMERICA = re.compile(r'\b(\d{1,2})[/\.-](\d{1,2})[/\.-](\d{2,4})\b')
MESES_EXTENSO = {
    "janeiro": "01", "fevereiro": "02", "março": "03", "marco": "03",
    "abril": "04", "maio": "05", "junho": "06", "julho": "07",
    "agosto": "08", "setembro": "09", "outubro": "10", "novembro": "11", "dezembro": "12"
}
REGEX_DATA_EXTENSO = re.compile(
    r'\b(\d{1,2})\s+de\s+(janeiro|fevereiro|março|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\s+de\s+(\d{4})\b',
    re.IGNORECASE
)


class ResultadoThoth(BaseModel):
    """Ficha analítica de extração textual e documental do Thoth."""
    sucesso: bool = Field(description="Se a extração de OCR foi executada com sucesso")
    status_ocr: str = Field(description="'🟢 TEXTO_ABUNDANTE', '🟡 TEXTO_PARCIAL' ou '🔴 SEM_TEXTO'")
    tamanho_caracteres: int = Field(default=0)
    texto_completo: str = Field(default="", description="Transcrição integral bruta do OCR")
    
    # Metadados Cirúrgicos Extraídos
    cids: List[str] = Field(default_factory=list, description="Lista de CIDs-10 identificados")
    crms: List[str] = Field(default_factory=list, description="Números de CRM/Conselho médico identificados")
    datas: List[str] = Field(default_factory=list, description="Datas encontradas no documento (formato YYYY-MM-DD)")
    data_oficial: Optional[str] = Field(default=None, description="Data mais provável de emissão do documento")
    paciente_detectado: Optional[str] = Field(default=None, description="Nome do paciente extraído textualmente")
    emissor_detectado: Optional[str] = Field(default=None, description="Instituição ou médico emissor")

    # Gatilhos Semânticos Rígidos
    gatilhos_laudo: List[str] = Field(default_factory=list)
    gatilhos_receita: List[str] = Field(default_factory=list)
    gatilhos_exame: List[str] = Field(default_factory=list)
    gatilhos_inss: List[str] = Field(default_factory=list)
    
    # Recomendação Preliminar do Escriba
    categoria_sugerida: Optional[str] = Field(default=None)
    tempo_execucao_s: float = Field(default=0.0)


class ThothEscriba:
    """
    Agente Thoth: O Escriba Sagrado da CSOAM.
    Conecta-se ao Google Cloud Vision API para ler caligrafia médica, carimbos,
    receitas e laudos sem alucinações.
    """

    def __init__(self):
        self._cliente_vision = None

    def _obter_cliente(self):
        """Inicializa o cliente Cloud Vision com ADC ou credenciais de serviço."""
        if self._cliente_vision is None:
            try:
                self._cliente_vision = vision.ImageAnnotatorClient()
            except Exception as e:
                print(f"⚠️ [Thoth] Falha ao inicializar Google Cloud Vision Client: {e}")
                self._cliente_vision = None
        return self._cliente_vision

    def _padronizar_data(self, dia_str: str, mes_str: str, ano_str: str) -> Optional[str]:
        """Normaliza dia, mês e ano para YYYY-MM-DD com validação de plausibilidade."""
        try:
            d = int(dia_str)
            m = int(mes_str)
            a = int(ano_str)
            if a < 100:
                a += 2000 if a < 50 else 1900
            
            # Validação básica
            if 1 <= d <= 31 and 1 <= m <= 12 and 1950 <= a <= 2035:
                return f"{a:04d}-{m:02d}-{d:02d}"
        except Exception:
            pass
        return None

    def _extrair_datas(self, texto: str) -> List[str]:
        """Localiza e normaliza todas as datas no texto em ordem cronológica."""
        datas = set()

        # 1. Datas numéricas (DD/MM/AAAA)
        for match in REGEX_DATA_NUMERICA.finditer(texto):
            dia, mes, ano = match.groups()
            data_norm = self._padronizar_data(dia, mes, ano)
            if data_norm:
                datas.add(data_norm)

        # 2. Datas por extenso (DD de Mês de AAAA)
        for match in REGEX_DATA_EXTENSO.finditer(texto):
            dia, mes_nome, ano = match.groups()
            mes_num = MESES_EXTENSO.get(mes_nome.lower())
            if mes_num:
                data_norm = self._padronizar_data(dia, mes_num, ano)
                if data_norm:
                    datas.add(data_norm)

        datas_ordenadas = sorted(list(datas))
        return datas_ordenadas

    def _extrair_cids(self, texto: str) -> List[str]:
        """Identifica CIDs-10 legítimos no texto evitando ruídos."""
        cids = set()
        padroes_contexto = [
            r'(?:CID(?:-?10)?|DIAGN[OÓ]STICO|HIP[OÓ]TESE|PATOLOGIA)[\s.:-]*([A-Z]\d{2}(?:\.\d{1,2})?)',
            r'\b([A-Z]\d{2}\.\d{1,2})\b'
        ]
        for p in padroes_contexto:
            for match in re.finditer(p, texto, re.IGNORECASE):
                cid_candidato = match.group(1).upper()
                cids.add(cid_candidato)

        if not cids:
            for match in REGEX_CID.finditer(texto):
                cid = match.group(1).upper()
                if cid not in ("A04", "A01", "B01"):
                    cids.add(cid)

        return sorted(list(cids))

    def _extrair_crms(self, texto: str) -> List[str]:
        """Localiza CRMs no carimbo médico."""
        crms = set()
        for match in REGEX_CRM.finditer(texto):
            uf1, num, uf2 = match.groups()
            uf = (uf1 or uf2 or "").upper()
            crm_str = f"CRM/{uf} {num}" if uf else f"CRM {num}"
            crms.add(crm_str)
        return sorted(list(crms))

    def _detectar_gatilhos_semanticos(self, texto: str) -> Dict[str, List[str]]:
        """Mapeia palavras-chave determinísticas no texto transcrito."""
        texto_lower = texto.lower()
        
        dicionario_gatilhos = {
            "laudo": [
                "relatório médico", "relatorio medico", "laudo médico", "laudo medico",
                "atestado médico", "atestado medico", "atesto para os devidos fins",
                "declaro para os devidos fins", "incapacidade laborativa", "incapacidade laboral",
                "repouso de", "afastamento de", "perícia médica", "sabi", "pericia medica",
                "em tratamento por", "apresenta sequela", "quadro clínico de"
            ],
            "receita": [
                "receituário", "receituario", "prescrição", "prescricao", "uso oral",
                "uso tópico", "uso continuo", "tomar", "comprimido", "comprimidos",
                "gotas", "posologia", "1 cp", "2 cp", "mg/dia", "de 8/8h", "de 12/12h"
            ],
            "exame": [
                "laudo de exame", "ressonância magnética", "tomografia computadorizada",
                "ultrassonografia", "ecocardiograma", "hemograma", "raio-x", "radiografia",
                "impressão diagnóstica", "conclusão:", "nota:", "método:", "resultado:"
            ],
            "inss": [
                "cadastro nacional de informações sociais", "cnis", "carta de concessão",
                "memória de cálculo", "hiscre", "comunicação de decisão", "agendamento de perícia",
                "instituto nacional do seguro social", "previdência social", "meu inss"
            ]
        }

        encontrados = {}
        for categoria, lista_palavras in dicionario_gatilhos.items():
            encontrados[categoria] = [g for g in lista_palavras if g in texto_lower]

        return encontrados

    def extrair_texto_arquivo(self, caminho_arquivo: str) -> ResultadoThoth:
        """
        Executa a extração OCR via Google Cloud Vision API.
        Suporta imagens (JPEG, PNG, WEBP, etc.) e PDFs.
        """
        inicio = time.time()
        ext = os.path.splitext(caminho_arquivo)[1].lower()
        texto_acumulado = []

        cliente = self._obter_cliente()
        if not cliente:
            return ResultadoThoth(
                sucesso=False,
                status_ocr="🔴 SEM_TEXTO",
                texto_completo="",
                tempo_execucao_s=round(time.time() - inicio, 2)
            )

        try:
            # 1. Tratamento para PDF
            if ext == ".pdf":
                doc = pymupdf.open(caminho_arquivo)
                total_paginas = len(doc)
                
                # Primeiro verifica se o PDF já contém texto digital nítido
                texto_digital = ""
                for pag in doc:
                    texto_digital += pag.get_text() + "\n"
                
                # Se tiver texto digital farto (> 120 caracteres legíveis), aproveita nativamente
                if len(texto_digital.strip()) > 120:
                    texto_acumulado.append(texto_digital)
                else:
                    # PDF escaneado (imagens): Renderiza as primeiras 3 páginas e a última
                    indices = list(range(min(3, total_paginas)))
                    if total_paginas > 3 and (total_paginas - 1) not in indices:
                        indices.append(total_paginas - 1)

                    for idx in indices:
                        pix = doc[idx].get_pixmap(dpi=150)
                        img_bytes = pix.tobytes("jpeg")
                        image = vision.Image(content=img_bytes)
                        res = cliente.document_text_detection(image=image)
                        if res.full_text_annotation and res.full_text_annotation.text:
                            texto_acumulado.append(res.full_text_annotation.text)
                doc.close()

            # 2. Tratamento para Imagens (JPEG, PNG, etc)
            else:
                with open(caminho_arquivo, "rb") as f_img:
                    conteudo_bytes = f_img.read()
                
                image = vision.Image(content=conteudo_bytes)
                res = cliente.document_text_detection(image=image)
                if res.full_text_annotation and res.full_text_annotation.text:
                    texto_acumulado.append(res.full_text_annotation.text)

            texto_final = "\n".join(texto_acumulado).strip()
            tam = len(texto_final)

            # Classifica abundância de texto
            if tam > 200:
                status_ocr = "🟢 TEXTO_ABUNDANTE"
            elif tam > 30:
                status_ocr = "🟡 TEXTO_PARCIAL"
            else:
                status_ocr = "🔴 SEM_TEXTO"

            # Extração Cirúrgica de Entidades
            cids = self._extrair_cids(texto_final)
            crms = self._extrair_crms(texto_final)
            datas = self._extrair_datas(texto_final)
            gatilhos = self._detectar_gatilhos_semanticos(texto_final)

            # Data Oficial: Prioriza a data mais recente ou a última encontrada (geralmente no rodapé)
            data_oficial = datas[-1] if datas else None

            # Sugestão de Categoria com base em Regras Canônicas Rígidas
            categoria_sugerida = None
            if gatilhos["inss"]:
                categoria_sugerida = "4. INSS"
            
            # REGRA MÁXIMA CSOAM: Se tem atestado de incapacidade OU CID clínico, é Laudo Médico!
            if gatilhos["laudo"] or (cids and "repouso" in texto_final.lower()):
                categoria_sugerida = "1. LAUDOS E RELATÓRIOS"
            elif gatilhos["receita"] and not gatilhos["laudo"]:
                categoria_sugerida = "2. RECEITAS MÉDICAS"
            elif gatilhos["exame"] and not gatilhos["laudo"]:
                categoria_sugerida = "3. EXAMES"

            tempo_total = round(time.time() - inicio, 2)

            return ResultadoThoth(
                sucesso=True,
                status_ocr=status_ocr,
                tamanho_caracteres=tam,
                texto_completo=texto_final,
                cids=cids,
                crms=crms,
                datas=datas,
                data_oficial=data_oficial,
                gatilhos_laudo=gatilhos["laudo"],
                gatilhos_receita=gatilhos["receita"],
                gatilhos_exame=gatilhos["exame"],
                gatilhos_inss=gatilhos["inss"],
                categoria_sugerida=categoria_sugerida,
                tempo_execucao_s=tempo_total
            )

        except Exception as e:
            print(f"⚠️ [Thoth] Erro no processamento OCR de '{os.path.basename(caminho_arquivo)}': {e}")
            return ResultadoThoth(
                sucesso=False,
                status_ocr="🔴 SEM_TEXTO",
                texto_completo="",
                tempo_execucao_s=round(time.time() - inicio, 2)
            )
