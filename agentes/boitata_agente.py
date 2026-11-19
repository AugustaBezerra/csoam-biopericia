#!/usr/bin/env python3
"""
🔥 BOITATÁ — O OLHO CLÍNICO & GUARDIÃO ESPACIAL (CSOAM)
Agente de Inteligência Artificial para Inspeção Visual e Geométrica:
- Análise de layout, timbres e carimbos
- Orientação espacial (cálculo de rotação para documento ficar 100% em pé)
- Detecção de sombras de celular, amassados, cortes de margem e reflexos
- Identificação de fotografias clínicas (leitos, cirurgias, lesões e raio-x)
"""

import os
import sys
import json
import time
import io
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from PIL import Image, ImageOps
import pymupdf

from google import genai
from google.genai import types

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)




class ResultadoBoitata(BaseModel):
    """Ficha de inspeção visual, espacial e geométrica do Boitatá."""
    rotacao_necessaria_graus: int = Field(
        default=0,
        description="Graus no sentido horário para deixar a folha perfeitamente em pé (0, 90, 180 ou 270)"
    )
    tipo_visual: str = Field(
        description="'DOCUMENTO_TEXTUAL', 'FOTOGRAFIA_CLINICA', 'EXAME_DE_IMAGEM' ou 'IDENTIFICACAO_PESSOAL'"
    )
    qualidade_visual: str = Field(
        description="'NITIDO', 'SOMBRA_CELULAR', 'DOBRADO', 'EMBACADO' ou 'CORTE_MARGEM'"
    )
    tem_timbre: bool = Field(default=False, description="Presença de logotipo ou cabeçalho institucional")
    tem_carimbo_assinatura: bool = Field(default=False, description="Presença visual de carimbo médico ou assinatura")
    tem_tabela_ou_colunas: bool = Field(default=False, description="Formatação em colunas ou tabelas numéricas")
    status_legibilidade: str = Field(description="'🟢 LEGÍVEL', '🟡 PARCIALMENTE LEGÍVEL' ou '🔴 ILEGÍVEL'")
    categoria_visual_sugerida: str = Field(
        description="Classificação baseada puramente na geometria visual e layout (1 a 5)"
    )
    descricao_visual: str = Field(description="Resumo de 1 a 2 linhas do que os olhos do Boitatá veem na imagem")
    alerta_qualidade: Optional[str] = Field(default=None, description="Avisos sobre iluminação ou enquadramento")
    tempo_execucao_s: float = Field(default=0.0)


class BoitataVisual:
    """
    Agente Boitatá: Os Olhos de Fogo da Floresta.
    Enxerga através de sombras e imperfeições físicas, garantindo que nenhum
    documento fique deitado e que fotografias clínicas sejam respeitadas.
    """

    def __init__(self):
        from hermes_agente import inicializar_cliente_genai
        self.client = inicializar_cliente_genai()

    def normalizar_imagem_bytes(self, caminho_imagem: str, max_dim: int = 1600) -> bytes:
        """Prepara a imagem corrigindo orientação EXIF e redimensionando para o Gemini."""
        img = Image.open(caminho_imagem)
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "P", "CMYK"):
            img = img.convert("RGB")
        w, h = img.size
        if max(w, h) > max_dim:
            ratio = max_dim / float(max(w, h))
            novo_tamanho = (int(w * ratio), int(h * ratio))
            img = img.resize(novo_tamanho, Image.Resampling.LANCZOS)
        
        saida = io.BytesIO()
        img.save(saida, format="JPEG", quality=88)
        saida.seek(0)
        return saida.getvalue()

    def inspecionar_visual(self, caminho_arquivo: str) -> ResultadoBoitata:
        """
        Executa a análise visual profunda do documento com o Gemini 2.5 Flash.
        """
        inicio = time.time()
        ext = os.path.splitext(caminho_arquivo)[1].lower()

        prompt_boitata = """
Você é Boitatá (🔥), o Olho Clínico e Guardião Espacial da CSOAM.
Sua missão é analisar o documento puramente pelo prisma VISUAL, GEOMÉTRICO e FÍSICO.

DIRETRIZES FUNDAMENTAIS DO BOITATÁ:
1. ORIENTAÇÃO ESPACIAL (DOCUMENTO SEMPRE EM PÉ):
   - O médico da CSOAM precisa ler a folha na vertical (orientação retrato).
   - Analise se as linhas de texto, cabeçalhos ou carimbos estão deitados ou de cabeça para baixo:
     * 0: O documento já está em pé (leitura normal de cima para baixo).
     * 90: O documento está deitado com o topo voltado para a esquerda (gire 90° no sentido horário).
     * 180: O documento está de ponta-cabeça (gire 180°).
     * 270: O documento está deitado com o topo voltado para a direita (gire 270° no sentido horário).

2. TIPO VISUAL DO ARQUIVO:
   - "DOCUMENTO_TEXTUAL": Folha timbrada, receituário, atestado, formulário impresso ou datilografado.
   - "FOTOGRAFIA_CLINICA": Foto de paciente, lesão cutânea, cicatriz cirúrgica, membro engessado, leito de hospital ou procedimento.
   - "EXAME_DE_IMAGEM": Tomografia com múltiplos cortes escuros, raio-X com contraste ósseo ou ultrassonografia.
   - "IDENTIFICACAO_PESSOAL": RG, CNH, Certidão, Cartão do SUS ou Carteira de Trabalho.

3. REGRA SUPREMA DE LEGIBILIDADE:
   - NUNCA marque uma FOTOGRAFIA_CLINICA ou EXAME_DE_IMAGEM como "🔴 ILEGÍVEL" apenas por não conter texto! Se a lesão ou imagem médica está visível, é "🟢 LEGÍVEL".
   - Marque "🔴 ILEGÍVEL" somente se a foto estiver completamente preta, totalmente estourada de luz branca ou com borrão tão extremo que nada possa ser distinguido.

4. CATEGORIA VISUAL SUGERIDA (BASEADA NO LAYOUT):
   - "1. LAUDOS E RELATÓRIOS": Papel timbrado com corpo de texto descritivo e carimbo no rodapé.
   - "2. RECEITAS MÉDICAS": Receituário simples/controle especial com lista de itens numerados e linhas de posologia.
   - "3. EXAMES": Tabela com colunas de valores de referência, ou imagem radiológica/ultrassom.
   - "4. INSS": Formulário com tabelas previdenciárias densas (CNIS, Carta de Concessão).
   - "5. OUTROS": RG, CNH, comprovante de endereço ou fotos avulsas.

Retorne estritamente um JSON com o esquema tipado.
"""

        try:
            partes_conteudo = []
            if ext == ".pdf":
                doc = pymupdf.open(caminho_arquivo)
                # Pega a primeira página do PDF como imagem para o Boitatá olhar o layout
                pix = doc[0].get_pixmap(dpi=150)
                doc.close()
                img_bytes = pix.tobytes("jpeg")
                partes_conteudo.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
            else:
                img_bytes = self.normalizar_imagem_bytes(caminho_arquivo)
                partes_conteudo.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))

            from hermes_agente import MODELOS_PREFERENCIAIS
            ultimo_erro = None
            for tentativa in range(1, 4):
                for modelo in MODELOS_PREFERENCIAIS:
                    try:
                        res = self.client.models.generate_content(
                            model=modelo,
                            contents=partes_conteudo + [prompt_boitata],
                            config=types.GenerateContentConfig(
                                response_mime_type="application/json",
                                response_schema=ResultadoBoitata,
                                temperature=0.0
                            )
                        )
                        dados = json.loads(res.text)
                        dados["tempo_execucao_s"] = round(time.time() - inicio, 2)
                        return ResultadoBoitata(**dados)
                    except Exception as e_gen:
                        ultimo_erro = e_gen
                        time.sleep(1.0 * tentativa)
                        continue

            raise RuntimeError(f"Boitatá não obteve resposta visual: {ultimo_erro}")

        except Exception as e:
            print(f"⚠️ [Boitatá] Erro na inspeção de '{os.path.basename(caminho_arquivo)}': {e}")
            return ResultadoBoitata(
                rotacao_necessaria_graus=0,
                tipo_visual="DOCUMENTO_TEXTUAL",
                qualidade_visual="EMBACADO",
                tem_timbre=False,
                tem_carimbo_assinatura=False,
                tem_tabela_ou_colunas=False,
                status_legibilidade="🟡 PARCIALMENTE LEGÍVEL",
                categoria_visual_sugerida="5. OUTROS",
                descricao_visual=f"Falha na inspeção visual: {str(e)}",
                alerta_qualidade="Não foi possível inspecionar imagem.",
                tempo_execucao_s=round(time.time() - inicio, 2)
            )


if __name__ == "__main__":
    print("🔥 Testando Boitatá com análise visual e espacial...")
    boitata = BoitataVisual()
    caminho_teste = "drive_workdir/ELIAS CADTE DA SILVA FERREIRA/entrada/IMG-20260304-WA0144.jpeg"
    if os.path.exists(caminho_teste):
        res = boitata.inspecionar_visual(caminho_teste)
        print(f"Tipo Visual: {res.tipo_visual}")
        print(f"Rotação sugerida: {res.rotacao_necessaria_graus}°")
        print(f"Qualidade: {res.qualidade_visual}")
        print(f"Timbre: {res.tem_timbre} | Carimbo: {res.tem_carimbo_assinatura}")
        print(f"Categoria Visual: {res.categoria_visual_sugerida}")
        print(f"Descrição: {res.descricao_visual}")
        print(f"Tempo: {res.tempo_execucao_s}s")
    else:
        print("Arquivo de teste não localizado.")
