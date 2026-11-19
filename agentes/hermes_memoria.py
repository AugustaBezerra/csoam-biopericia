#!/usr/bin/env python3
"""
HERMES — MEMÓRIA ARQUIVÍSTICA E APRENDIZADO CONTÍNUO
Gerencia a base de conhecimento, armazena correções humanas e
injeta aprendizados prévios (Few-Shot) no raciocínio do modelo.
"""

import os
import json
import hashlib
from datetime import datetime

DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CAMINHO_MEMORIA_GLOBAL = os.path.join(DIR_ATUAL, "hermes_knowledge.json")

class HermesMemoria:
    """Gerenciador da Memória Biblioteconômica de Longo Prazo do Hermes."""

    def __init__(self, caminho_arquivo=CAMINHO_MEMORIA_GLOBAL):
        self.caminho_arquivo = caminho_arquivo
        self.memoria = self._carregar_memoria()

    def _carregar_memoria(self):
        """Carrega a base de aprendizado existente ou inicializa uma nova."""
        if os.path.exists(self.caminho_arquivo):
            try:
                with open(self.caminho_arquivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ [Hermes Memória] Falha ao ler memória existente: {e}")
        
        # Estrutura inicial da base de conhecimento
        return {
            "versao": "1.0",
            "agente": "Hermes - Arquivista Clínico CSOAM",
            "criado_em": datetime.now().isoformat(),
            "ultima_atualizacao": datetime.now().isoformat(),
            "padroes_reconhecidos": {
                "sabi_inss": {
                    "descricao": "Laudo Pericial SABI do INSS contendo avaliação clínica, exame físico ou indicação de incapacidade/CID",
                    "categoria_correta": "1. LAUDOS E RELATÓRIOS",
                    "justificativa": "Diretriz médica do Dr.: todo laudo de saúde com avaliação clínica e CID vai para Laudos, mesmo que emitido pelo INSS."
                },
                "comunicacao_decisao_inss": {
                    "descricao": "Comunicação de decisão de benefício do INSS (concessão/indeferimento sem laudo pericial anexo)",
                    "categoria_correta": "4. INSS",
                    "justificativa": "Documento puramente administrativo previdenciário."
                },
                "extrato_cnis": {
                    "descricao": "Extrato de Informações Sociais / CNIS / Histórico de créditos",
                    "categoria_correta": "4. INSS",
                    "justificativa": "Documento financeiro/cadastral previdenciário."
                }
            },
            "correcoes_humanas": []
        }

    def salvar(self):
        """Persiste o estado atual da memória em disco."""
        try:
            self.memoria["ultima_atualizacao"] = datetime.now().isoformat()
            with open(self.caminho_arquivo, "w", encoding="utf-8") as f:
                json.dump(self.memoria, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ [Hermes Memória] Erro ao persistir memória: {e}")

    def registrar_correcao_humana(self, nome_arquivo, categoria_anterior, categoria_correta, motivo="", usuario="Secretaria/Dr"):
        """
        Registra uma correção feita por um humano (Secretária ou Médico)
        para que o Hermes aprenda e nunca mais repita o mesmo erro de catalogação.
        """
        registro = {
            "data": datetime.now().isoformat(),
            "usuario": usuario,
            "arquivo": nome_arquivo,
            "categoria_anterior": categoria_anterior,
            "categoria_correta": categoria_correta,
            "motivo": motivo
        }
        self.memoria["correcoes_humanas"].append(registro)
        self.salvar()
        print(f"🧠 [Hermes Memória] Aprendizado registrado com sucesso: '{nome_arquivo}' -> {categoria_correta} (por {usuario})")

    def verificar_arquivo_correcoes_paciente(self, pasta_paciente):
        """
        Inspeciona se a equipe deixou um arquivo 'CORRECOES_DO_PACIENTE.json'
        na pasta do paciente e assimila automaticamente todas as correções.
        """
        caminho_correcoes = os.path.join(pasta_paciente, "CORRECOES_DO_PACIENTE.json")
        if not os.path.exists(caminho_correcoes):
            return

        try:
            with open(caminho_correcoes, "r", encoding="utf-8") as f:
                correcoes = json.load(f)
            
            print(f"\n📥 [Hermes Memória] Encontradas {len(correcoes)} correções manuais da equipe!")
            for arq, cat in correcoes.items():
                self.registrar_correcao_humana(
                    nome_arquivo=arq,
                    categoria_anterior="Auto-Identificado",
                    categoria_correta=cat,
                    motivo="Instrução direta da secretária/médico via CORRECOES_DO_PACIENTE.json"
                )
            print("✨ [Hermes Memória] Todas as correções foram assimiladas e gravadas no cérebro do Hermes.")
        except Exception as e:
            print(f"⚠️ [Hermes Memória] Erro ao ler 'CORRECOES_DO_PACIENTE.json': {e}")

    def obter_instrucoes_few_shot(self):
        """
        Gera um texto conciso com os aprendizados acumulados para ser
        injetado diretamente no prompt da IA, eliminando alucinações.
        """
        linhas = ["APRENDIZADOS ARQUIVÍSTICOS DA CLÍNICA CSOAM (CONSULTE RIGOROSAMENTE):"]
        
        for k, p in self.memoria.get("padroes_reconhecidos", {}).items():
            linhas.append(f"- Regra '{k}': {p['descricao']} => CLASSIFICAR EM '{p['categoria_correta']}'. ({p['justificativa']})")

        correcoes = self.memoria.get("correcoes_humanas", [])
        if correcoes:
            linhas.append("\nCORREÇÕES HUMANAS ANTERIORES DA EQUIPE MÉDICA (MEMÓRIA VIVA):")
            for c in correcoes[-5:]:
                linhas.append(f"- Arquivo similar a '{c['arquivo']}': classificado por humanos como '{c['categoria_correta']}'. Motivo: {c.get('motivo', 'Conferência clínica')}")

        # Injeta ativamente as diretrizes e regras de ouro ensinadas pela Mentora Atena
        caminho_atena = os.path.join(DIR_ATUAL, "atena_knowledge.json")
        if os.path.exists(caminho_atena):
            try:
                with open(caminho_atena, "r", encoding="utf-8") as f_at:
                    d_atena = json.load(f_at)
                    licoes = d_atena.get("licoes_distribuidas", [])
                    regras_hermes = [l["regra_ouro"] for l in licoes if l.get("agente_alvo") in ("hermes", "geral")]
                    if regras_hermes:
                        linhas.append("\nDIRETRIZES ATIVAS DA MENTORA ATENA (REGRAS DE OURO VIGENTES):")
                        for r in regras_hermes[-5:]:
                            linhas.append(f"- [Diretriz Vigente]: {r}")
            except Exception:
                pass

        return "\n".join(linhas)

    def sincronizar_com_drive(self, service, id_pasta_memoria: str) -> bool:
        """Faz o upload da versão mais recente da memória para o Google Drive."""
        if not service or not id_pasta_memoria:
            return False
        try:
            from googleapiclient.http import MediaFileUpload
            nome_arquivo = os.path.basename(self.caminho_arquivo)

            q = f"'{id_pasta_memoria}' in parents and name = '{nome_arquivo}' and trashed = false"
            res = service.files().list(q=q, fields="files(id)").execute()
            existentes = res.get("files", [])

            media = MediaFileUpload(self.caminho_arquivo, mimetype="application/json", resumable=False)
            if existentes:
                file_id = existentes[0]["id"]
                service.files().update(fileId=file_id, media_body=media).execute()
            else:
                meta = {"name": nome_arquivo, "parents": [id_pasta_memoria]}
                service.files().create(body=meta, media_body=media).execute()

            print(f"☁️ [Hermes Memória] '{nome_arquivo}' sincronizado com o Google Drive com sucesso!")
            return True
        except Exception as e:
            print(f"⚠️ [Hermes Memória] Falha ao sincronizar com Google Drive: {e}")
            return False

    def carregar_do_drive(self, service, id_pasta_memoria: str) -> bool:
        """Baixa a memória mais recente do Google Drive caso exista."""
        if not service or not id_pasta_memoria:
            return False
        try:
            from googleapiclient.http import MediaIoBaseDownload
            import io
            nome_arquivo = os.path.basename(self.caminho_arquivo)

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
            self.memoria = dados_drive
            self.salvar()
            print(f"☁️ [Hermes Memória] '{nome_arquivo}' restaurado com sucesso do Google Drive!")
            return True
        except Exception as e:
            print(f"⚠️ [Hermes Memória] Falha ao carregar do Google Drive: {e}")
            return False
