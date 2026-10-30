#!/usr/bin/env python3
"""
🌈 ÍRIS — MEMÓRIA DE COMUNICAÇÃO E DIRETRIZES DE ATENDIMENTO (CSOAM)
Gerencia a base de conhecimento de comunicação da Íris, diretrizes para
mensagens de WhatsApp de pacientes, comunicados da recepção e sincronização
permanente com o Google Drive.
"""

import os
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import List, Optional

FUSO_MANAUS = ZoneInfo("America/Manaus")
DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CAMINHO_MEMORIA_IRIS = os.path.join(DIR_ATUAL, "iris_knowledge.json")


class IrisMemoria:
    """Gerenciador da Memória de Comunicação e Humanização da Íris."""

    def __init__(self, caminho=CAMINHO_MEMORIA_IRIS):
        self.caminho = caminho
        self.dados = self._carregar()

    def _carregar(self) -> dict:
        """Carrega a base de memória local ou inicializa a base canônica."""
        if os.path.exists(self.caminho):
            try:
                with open(self.caminho, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ [Íris Memória] Falha ao ler memória existente: {e}")

        return {
            "versao": "1.0",
            "agente": "Íris — Assistente de Triagem e Comunicação CSOAM",
            "criado_em": datetime.now(FUSO_MANAUS).isoformat(),
            "ultima_atualizacao": datetime.now(FUSO_MANAUS).isoformat(),
            "diretrizes_comunicacao": {
                "acolhimento_humano": {
                    "regra": "Comunicar-se com gentileza, empatia e clareza, transmitindo segurança e tranquilidade ao paciente.",
                    "justificativa": "Humanização do atendimento médico-pericial da CSOAM."
                },
                "clareza_pedir_fotos": {
                    "regra": "Ao solicitar nova foto, explicar de forma simples o motivo (ex: sombra cobrindo a data, corte na assinatura) e instruir: apoiar o documento em superfície plana, com boa iluminação e sem cortar as bordas.",
                    "justificativa": "Facilitar o envio correto pelo paciente na primeira tentativa."
                },
                "formato_whatsapp_pronto": {
                    "regra": "A mensagem de WhatsApp para o paciente deve vir 100% pronta para o Serviço Social copiar e colar, com emojis amigáveis e tom acolhedor.",
                    "justificativa": "Agilidade operacional para o Serviço Social e equipe de acolhimento da clínica."
                },
                "neutralidade_institucional": {
                    "regra": "Todas as comunicações internas devem se dirigir de forma profissional e institucional ('Ao Serviço Social', 'À Equipe de Atendimento Social'). Aldrya atua como Assistente Social — NUNCA se refira a ela como secretária ou recepcionista.",
                    "justificativa": "Respeito à dignidade profissional e governança da clínica."
                }
            },
            "licoes_aprendidas": []
        }

    def salvar(self):
        """Salva a memória localmente em disco."""
        try:
            self.dados["ultima_atualizacao"] = datetime.now(FUSO_MANAUS).isoformat()
            with open(self.caminho, "w", encoding="utf-8") as f:
                json.dump(self.dados, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ [Íris Memória] Erro ao persistir memória em disco: {e}")

    def registrar_licao(self, item_ou_dict):
        """Registra uma correção ou diretriz nova de comunicação ensinada à Íris."""
        if hasattr(item_ou_dict, "paciente_identificado"):
            registro = {
                "data": datetime.now(FUSO_MANAUS).isoformat(),
                "paciente": item_ou_dict.paciente_identificado,
                "tema": item_ou_dict.tipo_documento_ou_dado,
                "o_que_foi_corrigido": item_ou_dict.o_que_foi_corrigido,
                "diretriz_correta": item_ou_dict.valor_ou_diretriz_correta,
                "regra_ouro": item_ou_dict.regra_para_futuro
            }
        else:
            registro = item_ou_dict

        self.dados.setdefault("licoes_aprendidas", []).append(registro)
        self.salvar()
        print(f"🌈 [Íris Memória] Nova diretriz assimilada para Íris: {registro.get('regra_ouro', '')}")

    def obter_instrucoes_comunicacao(self) -> str:
        """Gera o bloco de diretrizes para injetar no prompt de IA da Íris."""
        linhas = ["DIRETRIZES DE COMUNICAÇÃO E ACOLHIMENTO DA ÍRIS (MEMÓRIA VIVA):"]
        for k, v in self.dados.get("diretrizes_comunicacao", {}).items():
            linhas.append(f"- {v.get('regra')}")

        licoes = self.dados.get("licoes_aprendidas", [])
        if licoes:
            linhas.append("\nAPRENDIZADOS RECENTES COM A MENTORA ATENA E EQUIPE MÉDICA:")
            for l in licoes[-4:]:
                linhas.append(f"- {l.get('regra_ouro')}")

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

            print(f"☁️ [Íris Memória] '{nome_arquivo}' sincronizado com o Google Drive com sucesso!")
            return True
        except Exception as e:
            print(f"⚠️ [Íris Memória] Falha ao sincronizar com Google Drive: {e}")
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
            print(f"☁️ [Íris Memória] '{nome_arquivo}' restaurado com sucesso do Google Drive!")
            return True
        except Exception as e:
            print(f"⚠️ [Íris Memória] Falha ao carregar do Google Drive: {e}")
            return False
