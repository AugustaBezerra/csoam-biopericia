#!/usr/bin/env python3
"""
🦉 ATENA — MEMÓRIA EVOLUTIVA, AUTO-CORREÇÃO E REGISTRO PEDAGÓGICO (CSOAM)
Gerencia a base de conhecimento e auto-diretrizes da Atena, registra as lições
ensinadas por ela aos demais agentes (Hermes, Asclépio e Íris) e sincroniza
permanentemente com o Google Drive para evitar amnésia na nuvem.
"""

import os
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import List, Optional

FUSO_MANAUS = ZoneInfo("America/Manaus")
DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CAMINHO_MEMORIA_ATENA = os.path.join(DIR_ATUAL, "atena_knowledge.json")


class AtenaMemoria:
    """Gerenciador da Memória Evolutiva e Auto-Aprimoramento da Atena."""

    def __init__(self, caminho=CAMINHO_MEMORIA_ATENA):
        self.caminho = caminho
        self.dados = self._carregar()

    def _carregar(self) -> dict:
        """Carrega a base de memória local ou inicializa a base canônica."""
        if os.path.exists(self.caminho):
            try:
                with open(self.caminho, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ [Atena Memória] Falha ao ler memória existente: {e}")

        # Base inicial de auto-diretrizes e postura de mentoria
        return {
            "versao": "1.0",
            "agente": "Atena — Mentora & Auditora de IA (CSOAM)",
            "criado_em": datetime.now(FUSO_MANAUS).isoformat(),
            "ultima_atualizacao": datetime.now(FUSO_MANAUS).isoformat(),
            "diretrizes_mentor": {
                "fuso_horario_oficial": {
                    "regra": "Todas as operações, relatórios, assuntos e registros operam no fuso de Manaus - AM (America/Manaus, UTC-4).",
                    "origem": "Diretriz da Coordenação Augusta"
                },
                "deduplicacao_e_consolidacao": {
                    "regra": "Agrupar execuções por paciente e preservar a mais recente e consolidada, evitando nomes duplicados e falsas pendências.",
                    "origem": "Diretriz da Coordenação Augusta"
                },
                "drive_autoridade_oficial": {
                    "regra": "A pasta 03_PACIENTES_ORGANIZADOS no Google Drive é a autoridade máxima sobre quais pacientes foram atendidos naquele dia.",
                    "origem": "Diretriz Técnica CSOAM"
                },
                "acao_real_sob_demanda": {
                    "regra": "Ao receber pedidos de balanço ou relatório por e-mail, compilar e disparar a ação real imediatamente além de responder à conversa.",
                    "origem": "Diretriz Operacional CSOAM"
                },
                "pedagogia_ativa": {
                    "regra": "Identificar erros na raiz e formular regras de ouro acionáveis para Hermes, Asclépio e Íris.",
                    "origem": "Missão Institucional Atena"
                }
            },
            "auto_correcoes": [
                {
                    "data": "2026-10-17T08:30:00-04:00",
                    "tema": "Fuso Horário Manaus e Disparo por E-mail",
                    "erro_anterior": "Respondia textualmente aos pedidos sem acionar a função de disparo e usava relógio UTC.",
                    "postura_corrigida": "Fuso Manaus estrito em todas as instâncias e acionamento programático de relatórios solicitados por e-mail."
                },
                {
                    "data": "2026-10-17T09:05:00-04:00",
                    "tema": "Deduplicação de Pacientes no Balanço Noturno",
                    "erro_anterior": "Listava múltiplas execuções do mesmo paciente (ex: Inglesson), exibindo pendência superada e nome duplicado.",
                    "postura_corrigida": "Deduplicar registros por paciente mantendo apenas a última execução consolidada (100% aprovado)."
                }
            ],
            "licoes_distribuidas": []
        }

    def salvar(self):
        """Salva a memória localmente em disco."""
        try:
            self.dados["ultima_atualizacao"] = datetime.now(FUSO_MANAUS).isoformat()
            with open(self.caminho, "w", encoding="utf-8") as f:
                json.dump(self.dados, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ [Atena Memória] Erro ao persistir memória em disco: {e}")

    def registrar_auto_correcao(self, tema: str, erro_anterior: str, postura_corrigida: str):
        """Registra uma correção sobre a própria Atena para evolução contínua."""
        registro = {
            "data": datetime.now(FUSO_MANAUS).isoformat(),
            "tema": tema,
            "erro_anterior": erro_anterior,
            "postura_corrigida": postura_corrigida
        }
        self.dados.setdefault("auto_correcoes", []).append(registro)
        self.salvar()
        print(f"🦉 [Atena Memória] Auto-correção assimilada: '{tema}' -> {postura_corrigida}")

    def registrar_licao_distribuida(self, agente_alvo: str, paciente: str, regra_ouro: str, justificativa: str = ""):
        """Registra no histórico da Atena qual ensinamento ela transmitiu aos outros agentes com deduplicação inteligente."""
        agente_alvo_limpo = agente_alvo.lower().strip()
        regra_limpa = regra_ouro.strip()
        
        existentes = self.dados.setdefault("licoes_distribuidas", [])
        
        # Verifica se já existe regra idêntica ou muito parecida para o mesmo agente
        for item in existentes:
            if item.get("agente_alvo") == agente_alvo_limpo:
                regra_existente = item.get("regra_ouro", "").strip()
                # Se for idêntica ou contida uma na outra, apenas atualiza timestamp e justificativa
                if regra_limpa.lower() == regra_existente.lower() or (len(regra_limpa) > 30 and regra_limpa[:40].lower() in regra_existente.lower()):
                    item["data"] = datetime.now(FUSO_MANAUS).isoformat()
                    item["paciente"] = paciente
                    if justificativa:
                        item["justificativa"] = justificativa
                    self.salvar()
                    print(f"🦉 [Atena Mentora] Regra já existente atualizada para {agente_alvo_limpo.upper()}: {regra_limpa[:60]}...")
                    return

        registro = {
            "data": datetime.now(FUSO_MANAUS).isoformat(),
            "agente_alvo": agente_alvo_limpo,
            "paciente": paciente,
            "regra_ouro": regra_limpa,
            "justificativa": justificativa
        }
        existentes.append(registro)
        self.salvar()
        print(f"🦉 [Atena Mentora] Nova regra inédita gravada para {agente_alvo_limpo.upper()}: {regra_limpa}")

    def obter_contexto_mentor_prompt(self) -> str:
        """Gera o contexto de Few-Shot e guardrails da Atena para injetar no modelo."""
        linhas = [
            "DIRETRIZES DE MENTORIA E AUTO-APRIMORAMENTO DA ATENA (MEMÓRIA VIVA):",
            f"- Fuso Horário de Trabalho: {self.dados.get('diretrizes_mentor', {}).get('fuso_horario_oficial', {}).get('regra', '')}",
            f"- Consolidação: {self.dados.get('diretrizes_mentor', {}).get('deduplicacao_e_consolidacao', {}).get('regra', '')}",
            f"- Fonte Oficial: {self.dados.get('diretrizes_mentor', {}).get('drive_autoridade_oficial', {}).get('regra', '')}"
        ]
        correcoes = self.dados.get("auto_correcoes", [])
        if correcoes:
            linhas.append("\nAUTO-CORREÇÕES E POSTURAS ASSIMILADAS:")
            for ac in correcoes[-3:]:
                linhas.append(f"- [{ac.get('tema')}]: {ac.get('postura_corrigida')}")

        return "\n".join(linhas)

    def sincronizar_com_drive(self, service, id_pasta_memoria: str) -> bool:
        """Faz o upload da versão mais recente da memória para o Google Drive."""
        if not service or not id_pasta_memoria:
            return False
        try:
            from googleapiclient.http import MediaFileUpload
            nome_arquivo = os.path.basename(self.caminho)

            # Verifica se já existe o arquivo no Drive e atualiza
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

            print(f"☁️ [Atena Memória] '{nome_arquivo}' sincronizado com o Google Drive com sucesso!")
            return True
        except Exception as e:
            print(f"⚠️ [Atena Memória] Falha ao sincronizar com Google Drive: {e}")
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
            print(f"☁️ [Atena Memória] '{nome_arquivo}' restaurado com sucesso do Google Drive!")
            return True
        except Exception as e:
            print(f"⚠️ [Atena Memória] Falha ao carregar do Google Drive: {e}")
            return False
