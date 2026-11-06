#!/usr/bin/env python3
"""
ASCLÉPIO — MEMÓRIA PERICIAL E APRENDIZADO CONTÍNUO
Gerencia a base de diretrizes médico-periciais ensinadas pelo Dr. Cleverson Redivo
e injeta aprendizados prévios (Few-Shot) no raciocínio do modelo Asclépio.
"""

import os
import json
from datetime import datetime
DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CAMINHO_MEMORIA_ASCLEPIO = os.path.join(DIR_ATUAL, "asclepio_knowledge.json")

class AsclepioMemoria:
    """Gerencia regras clínicas e periciais ensinadas pelo Dr. Cleverson."""

    def __init__(self, caminho=CAMINHO_MEMORIA_ASCLEPIO):
        self.caminho = caminho
        self.dados = self._carregar()

    def _carregar(self):
        if os.path.exists(self.caminho):
            try:
                with open(self.caminho, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ [Asclépio Memória] Falha ao ler memória pericial: {e}")

        # Base inicial canônica de diretrizes periciais e previdenciárias
        return {
            "versao": "1.0",
            "agente": "Asclépio — Cronista Pericial CSOAM",
            "criado_em": datetime.now().isoformat(),
            "ultima_atualizacao": datetime.now().isoformat(),
            "diretrizes_periciais": {
                "nexo_causal_b91": {
                    "descricao": "Benefício acidentário (B91) ou acidente de qualquer natureza não exige carência mínima de 12 meses.",
                    "justificativa": "Artigo 26, inciso II da Lei 8.213/91."
                },
                "isencao_carencia_doencas_graves": {
                    "descricao": "Doenças graves taxadas em lei (neoplasia maligna, cardiopatia grave, alienação mental, cegueira, etc.) isentam carência.",
                    "justificativa": "Artigo 151 da Lei 8.213/91 e Portaria Interministerial MTP/MS."
                },
                "periodo_graca_geral": {
                    "descricao": "O período de graça básico é de 12 meses após a cessação de contribuições ou benefício, podendo ser prorrogado para 24 meses se houver mais de 120 contribuições, e mais 12 meses se comprovada situação de desemprego involuntário.",
                    "justificativa": "Artigo 15 da Lei 8.213/91."
                }
            },
            "licoes_aprendidas": []
        }

    def salvar(self):
        try:
            self.dados["ultima_atualizacao"] = datetime.now().isoformat()
            with open(self.caminho, "w", encoding="utf-8") as f:
                json.dump(self.dados, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ [Asclépio Memória] Erro ao salvar memória: {e}")

    def registrar_licao(self, item_ou_dict):
        """Registra uma correção ou diretriz nova."""
        if hasattr(item_ou_dict, "paciente_identificado"):
            registro = {
                "data": datetime.now().isoformat(),
                "paciente": item_ou_dict.paciente_identificado,
                "dado_ou_doc": item_ou_dict.tipo_documento_ou_dado,
                "erro_anterior": item_ou_dict.o_que_foi_corrigido,
                "instrucao_medica": item_ou_dict.valor_ou_diretriz_correta,
                "regra_ouro": item_ou_dict.regra_para_futuro
            }
        else:
            registro = item_ou_dict

        self.dados["licoes_aprendidas"].append(registro)
        self.salvar()
        print(f"🧠 [Asclépio Memória] Nova diretriz assimilada para Asclépio: {registro.get('regra_ouro', '')}")

    def obter_instrucoes_few_shot(self) -> str:
        linhas = ["DIRETRIZES PERICIAIS E LIÇÕES ENSINADAS PELO DR. CLEVERSON (CONSULTE RIGOROSAMENTE):"]
        for k, d in self.dados.get("diretrizes_periciais", {}).items():
            linhas.append(f"- Regra '{k}': {d['descricao']} ({d['justificativa']})")
        licoes = self.dados.get("licoes_aprendidas", [])
        if licoes:
            linhas.append("\nAPRENDIZADOS RECENTES COM A EQUIPE MÉDICA (MEMÓRIA VIVA):")
            for l in licoes[-5:]:
                linhas.append(f"- {l.get('dado_ou_doc', '')}: {l.get('regra_ouro', '')}")
        return "\n".join(linhas)

    def sincronizar_com_drive(self, service, id_pasta_memoria: str) -> bool:
        """Faz o upload da versão mais recente da memória para o Google Drive."""
        if not service or not id_pasta_memoria:
            return False
        try:
            from googleapiclient.http import MediaFileUpload
            nome_arquivo = os.path.basename(self.caminho)

            q = f"'{id_pasta_memoria}' in parents and name = '{nome_arquivo}' and trashed = false"
            res = service.files().list(q=q, fields="files(id)").execute()
            existentes = res.get("files", [])

            media = MediaFileUpload(self.caminho, mimetype="application/json", resumable=False)
            if existentes:
                file_id = existentes[0]["id"]
                service.files().update(fileId=file_id, media_body=media).execute()
            else:
                meta = {"name": nome_arquivo, "parents": [id_pasta_memoria]}
                service.files().create(body=meta, media_body=media).execute()

            print(f"☁️ [Asclépio Memória] '{nome_arquivo}' sincronizado com o Google Drive com sucesso!")
            return True
        except Exception as e:
            print(f"⚠️ [Asclépio Memória] Falha ao sincronizar com Google Drive: {e}")
            return False

    def carregar_do_drive(self, service, id_pasta_memoria: str) -> bool:
        """Baixa a memória mais recente do Google Drive caso exista."""
        if not service or not id_pasta_memoria:
            return False
        try:
            from googleapiclient.http import MediaIoBaseDownload
            import io
            nome_arquivo = os.path.basename(self.caminho)

            q = f"'{id_pasta_memoria}' in parents and name = '{nome_arquivo}' and trashed = false"
            res = service.files().list(q=q, fields="files(id)").execute()
            existentes = res.get("files", [])
            if not existentes:
                return False

            req = service.files().get_media(fileId=existentes[0]["id"])
            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, req)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            fh.seek(0)
            dados_drive = json.loads(fh.read().decode("utf-8"))
            self.dados = dados_drive
            self.salvar()
            print(f"☁️ [Asclépio Memória] '{nome_arquivo}' restaurado com sucesso do Google Drive!")
            return True
        except Exception as e:
            print(f"⚠️ [Asclépio Memória] Falha ao carregar do Google Drive: {e}")
            return False
