#!/usr/bin/env python3
"""
🏛️ HERMES, ASCLÉPIO, ÍRIS & ATENA — SERVIÇO EM NUVEM 24/7 (CSOAM)
Gateway assíncrono e orquestrador autônomo para o Google Cloud Run.
Mantém escuta conversacional por e-mail e vigilância contínua do Google Drive,
operando 24 horas por dia sem depender de máquina local.
"""

import os
import sys
import urllib.parse

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
for sub in ["agentes", "servicos", "testes"]:
    p = os.path.join(PROJECT_ROOT, sub)
    if p not in sys.path:
        sys.path.insert(0, p)
import json
import time
import threading
from datetime import datetime
from zoneinfo import ZoneInfo
from http.server import HTTPServer, BaseHTTPRequestHandler
from robo_drive import executar_ciclo_drive

FUSO_MANAUS = ZoneInfo("America/Manaus")

# Estado global da execução de Hermes
STATUS_EXECUCAO = {
    "ocupado": False,
    "ultimo_inicio": None,
    "ultimo_fim": None,
    "ultima_conclusao": "Nenhuma execução recente",
    "total_execucoes": 0
}
LOCK_EXECUCAO = threading.Lock()

def worker_hermes_background():
    """Executa o ciclo do Hermes em segundo plano de forma desacoplada."""
    global STATUS_EXECUCAO
    try:
        print(f"\n🚀 [Hermes Gateway] Iniciando ciclo de auditoria em segundo plano às {datetime.now(FUSO_MANAUS).strftime('%H:%M:%S')} (Manaus)...")
        executar_ciclo_drive()
        try:
            from backend.firebase_worker import sincronizar_pasta02_firestore

            sincronizar_pasta02_firestore()
        except Exception as sync_err:
            print(f"⚠️ [Firestore Sync] Falha ao sincronizar Pasta 02: {sync_err}")
        STATUS_EXECUCAO["ultima_conclusao"] = f"Sucesso em {datetime.now(FUSO_MANAUS).strftime('%d/%m/%Y %H:%M:%S')}"
    except Exception as e:
        print(f"❌ [Hermes Gateway] Erro durante o ciclo: {e}")
        STATUS_EXECUCAO["ultima_conclusao"] = f"Erro: {str(e)} em {datetime.now(FUSO_MANAUS).strftime('%d/%m/%Y %H:%M:%S')}"
    finally:
        with LOCK_EXECUCAO:
            STATUS_EXECUCAO["ocupado"] = False
            STATUS_EXECUCAO["ultimo_fim"] = datetime.now(FUSO_MANAUS).isoformat()
            STATUS_EXECUCAO["total_execucoes"] += 1
        print("🏁 [Hermes Gateway] Ciclo em segundo plano encerrado com sucesso.")

def worker_atena_background(acao="fechamento_diario", data_alvo=None):
    """Executa a rotina da Atena em segundo plano."""
    try:
        from atena_agente import AtenaMentora
        print(f"\n🦉 [Atena Gateway] Iniciando '{acao}' às {datetime.now(FUSO_MANAUS).strftime('%H:%M:%S')} (Manaus)...")
        atena = AtenaMentora()
        if acao == "varredura_respostas":
            atena.processar_respostas_inbox()
        else:
            atena.executar_ciclo_noturno(data_alvo=data_alvo)
        print(f"🏁 [Atena Gateway] '{acao}' concluído com sucesso.")
    except Exception as e:
        print(f"❌ [Atena Gateway] Erro durante '{acao}': {e}")

def worker_apolo_semanal(destinatario="cr.equipe02@gmail.com", tema="geral", nome_solicitante="Karine"):
    """
    Executa o disparo do Boletim de Notícias e Criação de Conteúdo do Apolo.
    Gera as 8 pautas aprofundadas com o estilo do Dr. Cleverson (@drcleversonredivo),
    diagrama o PDF de alta fidelidade e envia para a Karine com corpo conciso.
    """
    try:
        from apolo_agente import ApoloNoticias
        print(f"\n☀️ [Apolo Gateway] Iniciando disparo de boletim para '{nome_solicitante}' ({destinatario}) às {datetime.now(FUSO_MANAUS).strftime('%H:%M:%S')} (Manaus)...")
        apolo = ApoloNoticias()
        resultado = apolo.processar_solicitacao_noticias(
            destinatario=destinatario,
            tema=tema,
            assunto_original="Boletim Semanal de Notícias e Conteúdo CSOAM",
            nome_solicitante=nome_solicitante
        )
        print(f"🏁 [Apolo Gateway] Boletim finalizado com status: {resultado.get('status')} em {resultado.get('tempo_s')}s.")
        return resultado
    except Exception as e:
        print(f"❌ [Apolo Gateway] Erro durante disparo do boletim: {e}")
        return {"status": "erro", "erro": str(e)}

def worker_apolo_diario_canal(destinatarios=None, tema="geral"):
    """
    Executa a geração e o envio dos 2 comunicados diários do Canal do WhatsApp do Dr. Cleverson.
    Dispara por e-mail para Dr. Cleverson (credivo75@gmail.com), Karine (cr.equipe02@gmail.com) e Augusta (august.engcomp@gmail.com).
    """
    try:
        from apolo_agente import ApoloNoticias
        print(f"\n☀️ [Apolo Gateway] Iniciando geração dos 2 comunicados diários do canal às {datetime.now(FUSO_MANAUS).strftime('%H:%M:%S')} (Manaus)...")
        apolo = ApoloNoticias()
        resultado = apolo.processar_rotina_diaria_canal(destinatarios=destinatarios, tema=tema)
        print(f"🏁 [Apolo Gateway] Comunicados diários enviados com status: {resultado.get('status')} em {resultado.get('tempo_s')}s.")
        return resultado
    except Exception as e:
        print(f"❌ [Apolo Gateway] Erro durante comunicados diários do canal: {e}")
        return {"status": "erro", "erro": str(e)}

def loop_escuta_conversacional():
    """Loop contínuo de escuta conversacional (Atena & Íris via IMAP)."""
    from escuta_conversacional import iniciar_escuta_continua
    print("👂 [Cloud Run] Iniciando escuta conversacional 24/7 (polling a cada 10s)...")
    try:
        iniciar_escuta_continua(intervalo_segundos=10)
    except Exception as e:
        print(f"⚠️ [Cloud Run] Erro inesperado na escuta conversacional: {e}")

def loop_vigilancia_drive():
    """Loop contínuo de vigilância da pasta 02_FILA_PROCESSAR no Google Drive (polling a cada 30s)."""
    print("🤖 [Cloud Run] Iniciando vigilância ativa do Google Drive 24/7 (polling a cada 30s)...")
    while True:
        try:
            time.sleep(30)
            deve_executar = False
            with LOCK_EXECUCAO:
                if not STATUS_EXECUCAO["ocupado"]:
                    STATUS_EXECUCAO["ocupado"] = True
                    STATUS_EXECUCAO["ultimo_inicio"] = datetime.now().isoformat()
                    deve_executar = True
            
            if deve_executar:
                try:
                    executar_ciclo_drive()
                    STATUS_EXECUCAO["ultima_conclusao"] = f"Sucesso em {datetime.now(FUSO_MANAUS).strftime('%d/%m/%Y %H:%M:%S')}"
                except Exception as e_drv:
                    STATUS_EXECUCAO["ultima_conclusao"] = f"Erro: {str(e_drv)} em {datetime.now(FUSO_MANAUS).strftime('%d/%m/%Y %H:%M:%S')}"
                    print(f"⚠️ [Cloud Run] Erro na vigilância automática do Drive: {e_drv}")
                finally:
                    with LOCK_EXECUCAO:
                        STATUS_EXECUCAO["ocupado"] = False
                        STATUS_EXECUCAO["ultimo_fim"] = datetime.now(FUSO_MANAUS).isoformat()
                        STATUS_EXECUCAO["total_execucoes"] += 1
        except Exception as e:
            print(f"⚠️ [Cloud Run] Erro inesperado no loop de vigilância do Drive: {e}")

def loop_agendador_semanal_apolo():
    """
    Agendador autônomo do Apolo:
    Executa toda segunda-feira entre 08h e 09h da manhã (fuso horário de Manaus - America/Manaus),
    garantindo que o relatório semanal com 8 pautas e PDF seja enviado pontualmente para Karine (cr.equipe02@gmail.com).
    """
    print("☀️ [Cloud Run] Agendador Semanal do Apolo ativo (toda segunda-feira entre 08h e 09h Manaus)...")
    ultimo_dia_disparado = None
    while True:
        try:
            agora = datetime.now(FUSO_MANAUS)
            hoje_str = agora.strftime("%Y-%m-%d")
            # Segunda-feira: weekday() == 0. Janela: 08:00 às 08:59:59 (Manaus)
            if agora.weekday() == 0 and 8 <= agora.hour < 9:
                if ultimo_dia_disparado != hoje_str:
                    print(f"📅 [Apolo Agendador] Segunda-feira detectada ({hoje_str} às {agora.strftime('%H:%M:%S')} Manaus). Disparando boletim semanal para Karine...")
                    ultimo_dia_disparado = hoje_str
                    worker_apolo_semanal(
                        destinatario="cr.equipe02@gmail.com",
                        tema="geral",
                        nome_solicitante="Karine"
                    )
            time.sleep(60)
        except Exception as e:
            print(f"⚠️ [Cloud Run] Erro no loop_agendador_semanal_apolo: {e}")
            time.sleep(60)

def loop_agendador_diario_comunicados_apolo():
    """
    Agendador diário do Apolo:
    Executa todos os dias pontualmente às 08h da manhã (fuso horário de Manaus - America/Manaus),
    gerando e enviando os 2 comunicados diários do Canal do WhatsApp para Dr. Cleverson, Karine e Augusta.
    """
    print("☀️ [Cloud Run] Agendador Diário de Comunicados do Apolo ativo (todos os dias das 08h às 09h Manaus)...")
    ultimo_dia_disparado = None
    while True:
        try:
            agora = datetime.now(FUSO_MANAUS)
            hoje_str = agora.strftime("%Y-%m-%d")
            # Janela diária das 08h (Manaus)
            if 8 <= agora.hour < 9:
                if ultimo_dia_disparado != hoje_str:
                    print(f"📅 [Apolo Agendador] Janela das 08h detectada ({hoje_str} às {agora.strftime('%H:%M:%S')} Manaus). Disparando 2 comunicados para o Canal do WhatsApp...")
                    ultimo_dia_disparado = hoje_str
                    worker_apolo_diario_canal(
                        destinatarios=["credivo75@gmail.com", "cr.equipe02@gmail.com", "august.engcomp@gmail.com"],
                        tema="geral"
                    )
            time.sleep(60)
        except Exception as e:
            print(f"⚠️ [Cloud Run] Erro no loop_agendador_diario_comunicados_apolo: {e}")
            time.sleep(60)

class HermesCloudRunHandler(BaseHTTPRequestHandler):
    def _responder_json(self, status_code, payload):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, HEAD")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-File-Name, X-Mime-Type, X-Prompt")
        self.end_headers()
        if getattr(self, "command", "GET") != "HEAD":
            self.wfile.write(json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"))

    def do_OPTIONS(self):
        """Preflight CORS para clientes web (Web Apolo / navegadores)."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, HEAD")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-File-Name, X-Mime-Type, X-Prompt")
        self.end_headers()

    def do_HEAD(self):
        """Suporte a requisições HEAD (verificação de integridade e download managers)."""
        self.do_GET()

    def do_GET(self):
        """Monitoramento de status e saúde do serviço."""
        if self.path in ("/status", "/health"):
            self._responder_json(200, {
                "agentes": ["🏛️ Hermes", "⚕️ Asclépio", "⚖️ Têmis", "🌈 Íris", "🦉 Atena", "☀️ Apolo"],
                "status_servico": "online 24/7",
                "ocupado": STATUS_EXECUCAO["ocupado"],
                "ultimo_inicio": STATUS_EXECUCAO["ultimo_inicio"],
                "ultimo_fim": STATUS_EXECUCAO["ultimo_fim"],
                "ultima_conclusao": STATUS_EXECUCAO["ultima_conclusao"],
                "total_execucoes": STATUS_EXECUCAO["total_execucoes"],
                "escuta_conversacional": "ativa (10s)",
                "vigilancia_drive": "ativa (30s)",
                "agendador_apolo": "Google Cloud Scheduler (08h Manaus) — Sem duplicidades em memória",
                "chat_apolo": "ativo (/apolo/chat)"
            })
        elif self.path == "/atena/status":
            try:
                from atena_agente import AtenaMentora
                atena = AtenaMentora()
                reg_h = len(atena.memoria_hermes.memoria.get("correcoes_humanas", []))
                reg_a = len(atena.memoria_asclepio.dados.get("licoes_aprendidas", []))
                reg_i = len(atena.memoria_iris.dados.get("licoes_aprendidas", []))
                auto_cor = len(atena.memoria_atena.dados.get("auto_correcoes", []))
                distrib = len(atena.memoria_atena.dados.get("licoes_distribuidas", []))
                self._responder_json(200, {
                    "agente": "🦉 Atena — Mentora & Auditora de IA (CSOAM)",
                    "status": "ativa 24/7 (Mentoria e Evolução Contínua)",
                    "regras_hermes_acumuladas": reg_h,
                    "regras_asclepio_acumuladas": reg_a,
                    "regras_iris_acumuladas": reg_i,
                    "auto_correcoes_atena": auto_cor,
                    "licoes_distribuidas_atena": distrib,
                    "memoria_persistente_drive": "05_MEMORIA_E_CONHECIMENTO_IA",
                    "destinatario_relatorio": os.getenv("ATENA_DESTINATARIO", "august.engcomp@gmail.com")
                })
            except Exception as e:
                self._responder_json(500, {"erro": str(e)})
        elif self.path == "/apolo/status":
            try:
                from apolo_agente import carregar_memoria_apolo
                mem = carregar_memoria_apolo()
                pref = mem.get("preferencias_agendamento", {})
            except Exception:
                pref = {}
            self._responder_json(200, {
                "agente": "☀️ Apolo — Inteligência de Notícias, Tendências & Criação de Conteúdo (CSOAM)",
                "status": "ativo 24/7 (Co-piloto da Karine)",
                "agendamento": "Google Cloud Scheduler oficial (08h Manaus) — Sem duplicidades",
                "chat_endpoint": "/apolo/chat (com Function Calling & Tools ativas)",
                "destinatario_padrao": "cr.equipe02@gmail.com (Karine)",
                "preferencias_ativas": pref,
                "formato": "8 Pautas + Roteiros de Vídeo + Legendas + Dicas de Produção + PDF Executivo",
                "referencia_estilo": "@drcleversonredivo (Dr. Cleverson Redivo)"
            })
        elif self.path.startswith("/apolo/livros/download"):
            from urllib.parse import urlparse, parse_qs
            query = parse_qs(urlparse(self.path).query)
            arquivo = query.get("arquivo", [None])[0]
            if not arquivo:
                self._responder_json(400, {"erro": "Parâmetro 'arquivo' obrigatório."})
                return

            arquivo_seguro = os.path.basename(arquivo)
            locais_busca = [
                "/home/augusta/Documents/Comunicação/livros/livros_personalizados",
                "/tmp/livros_personalizados",
                os.path.join(PROJECT_ROOT, "recursos", "livros"),
                "/home/augusta/Documents/Comunicação/livros"
            ]
            caminho_final = None
            for pasta in locais_busca:
                p = os.path.join(pasta, arquivo_seguro)
                if os.path.exists(p) and os.path.isfile(p):
                    caminho_final = p
                    break

            if not caminho_final and arquivo_seguro.startswith("MINHA_PERICIA_DO_INSS_") and arquivo_seguro.endswith(".pdf"):
                try:
                    nome_paciente_raw = arquivo_seguro.replace("MINHA_PERICIA_DO_INSS_", "").replace(".pdf", "")
                    nome_paciente = nome_paciente_raw.replace("_", " ").strip()
                    print(f"⚡ [Apolo Download] Arquivo '{arquivo_seguro}' ausente na instância efêmera. Gerando sob demanda para '{nome_paciente}'...")
                    try:
                        from servicos import personalizador_livro
                    except ImportError:
                        import personalizador_livro
                    res_gen = personalizador_livro.personalizar_livro_individual(nome_paciente, "***.***.***-**")
                    if res_gen and os.path.exists(res_gen.get("pdf", "")):
                        caminho_final = res_gen["pdf"]
                except Exception as e_gen:
                    print(f"⚠️ [Apolo Download] Falha na auto-geração sob demanda: {e_gen}")

            if not caminho_final:
                self._responder_json(404, {"erro": f"Arquivo '{arquivo_seguro}' não encontrado."})
                return

            try:
                tamanho_bytes = os.path.getsize(caminho_final)
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", f'attachment; filename="{arquivo_seguro}"')
                self.send_header("Content-Length", str(tamanho_bytes))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                if getattr(self, "command", "GET") != "HEAD":
                    with open(caminho_final, "rb") as f:
                        while True:
                            bloco = f.read(64 * 1024)
                            if not bloco:
                                break
                            self.wfile.write(bloco)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:
                print(f"⚠️ [Apolo Download] Erro ao servir PDF: {e}")
            return
        elif self.path == "/apolo/livros/listar":
            try:
                from urllib.parse import quote
                pasta_saida = "/home/augusta/Documents/Comunicação/livros/livros_personalizados"
                if not os.path.exists(pasta_saida):
                    pasta_saida = "/tmp/livros_personalizados"
                arquivos = []
                if os.path.exists(pasta_saida):
                    for f in sorted(os.listdir(pasta_saida)):
                        if f.endswith(".pdf"):
                            arquivos.append({
                                "arquivo": f,
                                "tamanho_mb": round(os.path.getsize(os.path.join(pasta_saida, f)) / (1024 * 1024), 2),
                                "download_url": f"/apolo/livros/download?arquivo={quote(f)}"
                            })
                self._responder_json(200, {
                    "total": len(arquivos),
                    "livros": arquivos
                })
            except Exception as e:
                self._responder_json(500, {"erro": str(e)})
            return
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = """
            <!DOCTYPE html>
            <html>
            <head><title>CSOAM — Hub de Agentes de IA</title><meta charset='utf-8'></head>
            <body style='font-family: sans-serif; text-align: center; padding: 40px; background-color: #f7f9fc;'>
              <h1 style='color: #0A2540;'>🏛️ Ecossistema CSOAM — 6 Agentes de IA 24/7</h1>
              <p style='color: #4A5568;'>Hermes (Arquivista) • Asclépio (Cronista) • Têmis (Jurídica) • Íris (Mensageira) • Atena (Mentora) • Apolo (Redes/Notícias)</p>
              <div style='display: inline-block; padding: 12px 24px; background-color: #DEF7EC; border: 1px solid #31C48D; border-radius: 8px;'>
                <p style='color: #03543F; font-weight: bold; margin: 0;'>● Sistema Ativo na Nuvem 24/7 (Google Cloud Run / Vertex AI)</p>
              </div>
              <p style='margin-top: 25px; color: #718096;'>
                👂 Escuta de e-mails em tempo real: <b>Ativa</b><br>
                📂 Vigilância do Drive: <b>Ativa</b><br>
                ☀️ Boletim Semanal Apolo (Segundas 08h-09h): <b>Ativo</b>
              </p>
            </body>
            </html>
            """
            self.wfile.write(html.encode("utf-8"))

    def do_POST(self):
        """
        Disparo de tarefas e ciclos dos agentes.
        """
        global STATUS_EXECUCAO

        # Rota de integração com o Frontend (Firestore -> Hermes -> Drive)
        if self.path == "/firebase/processar":
            content_len = int(self.headers.get("Content-Length", 0))
            post_body = self.rfile.read(content_len) if content_len > 0 else b"{}"
            try:
                dados = json.loads(post_body.decode("utf-8") or "{}")
                pericia_id = dados.get("periciaId", "")
                arquivos = dados.get("arquivos", [])
                if not pericia_id:
                    self._responder_json(400, {"erro": "periciaId é obrigatório"})
                    return
                from backend.firebase_worker import init_firebase, processar_triagem_hermes

                db = init_firebase()
                resultado = processar_triagem_hermes(db, pericia_id, arquivos=arquivos)
                self._responder_json(200, {"status": "ok", **resultado})
            except Exception as e:
                self._responder_json(500, {"erro": str(e)})
            return

        # Rota de Fechamento Noturno da Atena (disparado às 23h pelo Cloud Scheduler)
        if self.path in ("/atena/fechamento-diario", "/atena/fechamento_diario"):
            thread_atena = threading.Thread(target=worker_atena_background, args=("fechamento_diario",), daemon=True)
            thread_atena.start()
            self._responder_json(200, {
                "status": "aceito",
                "agente": "🦉 Atena (Mentora CSOAM)",
                "mensagem": "Balanço noturno e relatório executivo iniciado em segundo plano.",
                "destinatario": os.getenv("ATENA_DESTINATARIO", "august.engcomp@gmail.com")
            })
            return

        # Rota de Varredura de Respostas da Atena
        if self.path in ("/atena/varredura-respostas", "/atena/varredura_respostas"):
            thread_atena = threading.Thread(target=worker_atena_background, args=("varredura_respostas",), daemon=True)
            thread_atena.start()
            self._responder_json(200, {
                "status": "aceito",
                "agente": "🦉 Atena (Mentora CSOAM)",
                "mensagem": "Varredura de feedbacks por e-mail iniciada em segundo plano."
            })
            return

        # Rota de Disparo do Boletim Semanal / Sob Demanda do Apolo
        if self.path in ("/apolo/disparo-semanal", "/apolo/disparo_semanal"):
            content_len = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_len) if content_len > 0 else b""
            tema = "geral"
            destinatario = "cr.equipe02@gmail.com"
            nome_solicitante = "Karine"
            if post_body:
                try:
                    payload = json.loads(post_body.decode('utf-8'))
                    tema = payload.get("tema", tema)
                    destinatario = payload.get("destinatario", destinatario)
                    nome_solicitante = payload.get("nome", nome_solicitante)
                except Exception:
                    pass

            thread_apolo = threading.Thread(
                target=worker_apolo_semanal,
                args=(destinatario, tema, nome_solicitante),
                daemon=True
            )
            thread_apolo.start()
            self._responder_json(200, {
                "status": "aceito",
                "agente": "☀️ Apolo (Inteligência de Conteúdo & Redes CSOAM)",
                "mensagem": f"Disparo de boletim ({tema}) com 8 pautas e PDF iniciado em segundo plano.",
                "destinatario": destinatario,
                "solicitante": nome_solicitante
            })
            return

        # Rota de Disparo dos Comunicados Diários do Canal do WhatsApp
        if self.path in ("/apolo/comunicados-canal", "/apolo/comunicados_canal"):
            content_len = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_len) if content_len > 0 else b""
            dests = ["credivo75@gmail.com", "cr.equipe02@gmail.com", "august.engcomp@gmail.com"]
            tema = "geral"
            if post_body:
                try:
                    payload = json.loads(post_body.decode('utf-8'))
                    if "destinatarios" in payload:
                        dests = payload["destinatarios"]
                    tema = payload.get("tema", tema)
                except Exception:
                    pass

            thread_com = threading.Thread(
                target=worker_apolo_diario_canal,
                args=(dests, tema),
                daemon=True
            )
            thread_com.start()
            self._responder_json(200, {
                "status": "aceito",
                "agente": "☀️ Apolo (Inteligência de Conteúdo & Redes CSOAM)",
                "mensagem": "Geração e envio dos 2 comunicados diários do canal iniciados em segundo plano.",
                "destinatarios": dests
            })
            return

        # Rota Unificada de Chat do Apolo (Web Apolo + Function Calling / Ações Reais)
        if self.path in ("/apolo/chat", "/chat"):
            content_len = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_len) if content_len > 0 else b""
            mensagem = ""
            historico = []
            user_name = "Karine"
            if post_body:
                try:
                    payload = json.loads(post_body.decode('utf-8'))
                    mensagem = payload.get("message", "")
                    historico = payload.get("history", [])
                    user_name = payload.get("userName", user_name)
                except Exception as e:
                    print(f"⚠️ [Apolo Gateway] Erro ao parsear JSON do chat: {e}")

            if not mensagem:
                self._responder_json(400, {"error": "Mensagem vazia."})
                return

            try:
                from apolo_agente import processar_chat_apolo
                print(f"💬 [Apolo Chat] Mensagem recebida de '{user_name}': {mensagem[:80]}...")
                resultado = processar_chat_apolo(
                    mensagem=mensagem,
                    historico=historico,
                    user_name=user_name
                )
                self._responder_json(200, resultado)
            except Exception as e:
                print(f"❌ [Apolo Gateway] Erro no processamento do chat: {e}")
                self._responder_json(500, {"error": str(e)})
            return

        # Rota de Transcrição de Áudio (Clipe 📎 ou Microfone 🎙️ do Web Apolo)
        if self.path in ("/apolo/audio/transcrever", "/audio/transcrever"):
            content_len = int(self.headers.get('Content-Length', 0))
            if content_len <= 0 or content_len > 30 * 1024 * 1024:
                self._responder_json(400, {"erro": "Áudio inválido ou maior que 30MB."})
                return

            post_body = self.rfile.read(content_len)
            nome_arquivo = urllib.parse.unquote(self.headers.get('X-File-Name', 'audio.webm'))
            mime_type = self.headers.get('X-Mime-Type', '').strip().lower()
            instrucao = urllib.parse.unquote(self.headers.get('X-Prompt', ''))

            # Garante MIME type compatível com Gemini pela extensão (especialmente .ogg do WhatsApp)
            ext_map = {
                ".ogg": "audio/ogg",
                ".opus": "audio/ogg",
                ".mp3": "audio/mpeg",
                ".wav": "audio/wav",
                ".m4a": "audio/mp4",
                ".aac": "audio/aac",
                ".webm": "audio/webm",
            }
            nome_lower = nome_arquivo.lower()
            for ext, mime_correto in ext_map.items():
                if nome_lower.endswith(ext):
                    mime_type = mime_correto
                    break
            if not mime_type or mime_type == "application/ogg":
                mime_type = "audio/ogg" if nome_lower.endswith((".ogg", ".opus")) else "audio/webm"

            try:
                from apolo_agente import transcrever_audio_apolo
                print(f"🎙️ [Apolo Áudio] Transcrevendo '{nome_arquivo}' ({mime_type}, {len(post_body)} bytes)...")
                res = transcrever_audio_apolo(
                    audio_bytes=post_body,
                    mime_type=mime_type,
                    instrucao_extra=instrucao
                )
                if res.get("status") == "sucesso":
                    self._responder_json(200, res)
                else:
                    self._responder_json(500, res)
            except Exception as e:
                print(f"❌ [Apolo Áudio Gateway] Erro: {e}")
                self._responder_json(500, {"status": "erro", "erro": str(e)})
            return

        # Rota de Upload de Novos Livros Matrizes (Clipe 📎 do Web Apolo)
        if self.path in ("/apolo/livros/upload", "/livros/upload"):
            content_len = int(self.headers.get('Content-Length', 0))
            if content_len <= 0:
                self._responder_json(400, {"erro": "Corpo da requisição vazio."})
                return

            post_body = self.rfile.read(content_len)
            nome_arquivo_header = self.headers.get("X-File-Name", "novo_livro_matriz.pdf")
            from urllib.parse import unquote
            nome_arquivo = os.path.basename(unquote(nome_arquivo_header))
            if not nome_arquivo.lower().endswith(".pdf"):
                nome_arquivo += ".pdf"

            pasta_destino = os.path.join(PROJECT_ROOT, "recursos", "livros")
            os.makedirs(pasta_destino, exist_ok=True)
            caminho_salvo = os.path.join(pasta_destino, nome_arquivo)

            try:
                with open(caminho_salvo, "wb") as f:
                    f.write(post_body)
                print(f"📚 [Apolo Upload] Novo livro matriz recebido com sucesso: {nome_arquivo} ({len(post_body)} bytes)")

                # Registra na memória do Apolo
                try:
                    from apolo_agente import carregar_memoria_apolo, salvar_memoria_apolo
                    mem = carregar_memoria_apolo()
                    if "livros_cadastrados" not in mem:
                        mem["livros_cadastrados"] = []
                    if nome_arquivo not in mem["livros_cadastrados"]:
                        mem["livros_cadastrados"].append(nome_arquivo)
                        salvar_memoria_apolo(mem)
                except Exception as me:
                    print(f"⚠️ [Apolo Upload] Erro ao registrar na memória: {me}")

                self._responder_json(200, {
                    "status": "sucesso",
                    "mensagem": f"Livro matriz '{nome_arquivo}' recebido e cadastrado com sucesso na biblioteca do Apolo!",
                    "arquivo": nome_arquivo,
                    "tamanho_bytes": len(post_body)
                })
            except Exception as e:
                print(f"❌ [Apolo Upload] Erro ao salvar matriz: {e}")
                self._responder_json(500, {"erro": str(e)})
            return

        # Rota de Análise em Tempo Real para Lives (Apolo & Asclépio)
        if self.path in ("/apolo/live/analisar", "/live/analisar"):
            content_len = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_len) if content_len > 0 else b""
            frame_b64 = None
            audio_texto = None
            tempo_minutos = 0
            topico_atual = "Geral / Perícia Médica"
            ultimo_gatilho = None
            if post_body:
                try:
                    payload = json.loads(post_body.decode('utf-8'))
                    frame_b64 = payload.get("frame_b64")
                    audio_texto = payload.get("audio_texto")
                    tempo_minutos = int(payload.get("tempo_minutos", 0))
                    topico_atual = payload.get("topico_atual", topico_atual)
                    ultimo_gatilho = payload.get("ultimo_gatilho")
                    print(f"👁️ [Apolo Live Gateway] Frame: {len(frame_b64) if frame_b64 else 0} bytes | Tópico: '{topico_atual}' | Áudio: '{audio_texto[:60] if audio_texto else 'sem áudio'}'")
                except Exception as pe:
                    print(f"⚠️ [Apolo Live Gateway] Erro ao decodificar JSON: {pe}")

            try:
                from apolo_agente import ApoloLiveDirector
                diretor = ApoloLiveDirector()
                res = diretor.analisar_momento_live(
                    frame_b64=frame_b64,
                    audio_texto=audio_texto,
                    tempo_live_minutos=tempo_minutos,
                    topico_atual=topico_atual,
                    ultimo_gatilho=ultimo_gatilho
                )
                self._responder_json(200, res)
            except Exception as e:
                print(f"❌ [Apolo Live Gateway] Erro durante análise da live: {e}")
                self._responder_json(500, {"status": "erro", "erro": str(e)})
            return

        # Rota Padrão: Processamento de Pacientes (Hermes + Asclépio + Íris)
        with LOCK_EXECUCAO:
            if STATUS_EXECUCAO["ocupado"]:
                print("⚠️ [Hermes Gateway] Chamada ignorada: Hermes já está em execução no momento.")
                self._responder_json(200, {
                    "status": "em_andamento",
                    "mensagem": "Hermes já está executando uma curadoria documental. Aguarde a finalização.",
                    "iniciado_em": STATUS_EXECUCAO["ultimo_inicio"]
                })
                return

            STATUS_EXECUCAO["ocupado"] = True
            STATUS_EXECUCAO["ultimo_inicio"] = datetime.now().isoformat()

        # Dispara o processamento pesado na thread em segundo plano
        thread = threading.Thread(target=worker_hermes_background, daemon=True)
        thread.start()

        print("⚡ [Hermes Gateway] Requisição aceita com resposta imediata. Thread em background iniciada.")
        self._responder_json(200, {
            "status": "aceito",
            "agente": "Hermes (Arquivista Clínico CSOAM)",
            "mensagem": "Ciclo de auditoria iniciado em segundo plano com sucesso.",
            "timestamp": STATUS_EXECUCAO["ultimo_inicio"],
            "dica": "Acompanhe os logs via 'gcloud beta run services logs tail robo-triagem-csoam' ou acesse o endpoint /status."
        })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HermesCloudRunHandler)
    print(f"🏛️ Servidor Hermes & Atena iniciado na porta {port}...")

    # Inicia as threads autônomas 24/7 em background
    threading.Thread(target=loop_escuta_conversacional, daemon=True).start()
    threading.Thread(target=loop_vigilancia_drive, daemon=True).start()

    # NOTA ARQUITETURAL:
    # Os agendamentos diário e semanal do Apolo foram migrados 100% para o Google Cloud Scheduler oficial,
    # que chama as rotas /apolo/comunicados-canal e /apolo/disparo-semanal pontualmente às 08:00:00 (Manaus).
    # As threads internas voláteis foram desativadas para eliminar permanentemente qualquer risco de disparos duplicados.
    print("⏰ [Cloud Run] Agendamento do Apolo 100% sob responsabilidade do Google Cloud Scheduler (sem threads duplicadas em memória).")

    server.serve_forever()

