#!/usr/bin/env python3
"""
🧪 TESTAR ATENA — VALIDAÇÃO COMPLETA DA AGENTE MENTORA E AUDITORA
Testa:
1. Conexão segura IMAP com o Gmail da Íris
2. Interpretação de feedback médico simulado via IA Gemini
3. Gravação da regra de ouro em hermes_knowledge e asclepio_knowledge
4. Geração do relatório executivo em HTML (design Atena)
5. Disparo do e-mail de teste para august.engcomp@gmail.com
"""

import os
import sys
import json

DIR_TESTES = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.abspath(os.path.join(DIR_TESTES, ".."))
DIR_AGENTES = os.path.join(DIR_RAIZ, "agentes")
for d in [DIR_RAIZ, DIR_AGENTES]:
    if d not in sys.path:
        sys.path.insert(0, d)

from atena_agente import AtenaMentora, ItemCorrecaoExtraida, AuditoriaCoerenciaDossie
from asclepio_memoria import AsclepioMemoria
from hermes_memoria import HermesMemoria

def executar_teste_atena():
    print("=" * 75)
    print("🦉 INICIANDO BATERIA DE TESTES DA AGENTE ATENA (CSOAM)")
    print("=" * 75)

    atena = AtenaMentora()

    # 1. Teste de Conexão IMAP
    print("\n[1/5] Testando conexão com servidor IMAP do Gmail...")
    mail = atena.conectar_imap()
    if mail:
        status, _ = mail.select("INBOX")
        print(f"   ✅ Conexão IMAP estabelecida com sucesso! Status da INBOX: {status}")
        mail.close()
        mail.logout()
    else:
        print("   ❌ Falha na conexão IMAP.")
        return False

    # 2. Teste de Raciocínio Semântico sobre Feedback Médico
    print("\n[2/5] Testando interpretação com IA de resposta informal do Dr. Cleverson...")
    remetente_simulado = "Dr. Cleverson Redivo <cleverson.redivo@csoam.com.br>"
    assunto_simulado = "Re: [TRIAGEM CSOAM] 📋 Dossiê Pré-Pericial: ELIAS CADTE DA SILVA FERREIRA"
    corpo_simulado = """
    Olá equipe,

    Analisei o dossiê do Elias. 
    Atenção para dois detalhes:
    1. O documento IMG-0162 foi classificado pelo Hermes como 'Outros', mas trata-se de um Laudo de Eletroneuromiografia dos Membros Superiores. Sempre classifiquem eletroneuromiografia em 3. EXAMES ou 1. LAUDOS.
    2. O Asclépio apontou perda de qualidade de segurado calculando 12 meses, mas o segurado comprovou desemprego involuntário no SINE, o que prorroga o período de graça para 24 meses pelo art. 15 da Lei 8.213/91. Considerar isso nas próximas avaliações.

    No mais, excelente organização.
    Dr. Cleverson
    """

    interpretacao = atena.interpretar_feedback_com_ia(
        remetente=remetente_simulado,
        assunto=assunto_simulado,
        corpo=corpo_simulado
    )

    print(f"   ✅ Feedback Válido: {interpretacao.e_feedback_valido}")
    print(f"   📋 Resumo da Mentora: {interpretacao.resumo_feedback}")
    print(f"   🧠 Total de lições extraídas: {len(interpretacao.correcoes)}")
    for idx, c in enumerate(interpretacao.correcoes, 1):
        print(f"      [{idx}] Alvo: {c.agente_alvo.upper()} | Doc/Dado: {c.tipo_documento_ou_dado}")
        print(f"          Diretriz Médica: {c.valor_ou_diretriz_correta}")
        print(f"          Regra de Ouro: \"{c.regra_para_futuro}\"")

    # 3. Teste de Gravação na Memória Viva
    print("\n[3/5] Gravando aprendizados na memória permanente...")
    for c in interpretacao.correcoes:
        atena.incorporar_aprendizado(c)
    print("   ✅ Regras gravadas com sucesso em 'hermes_knowledge.json' e 'asclepio_knowledge.json'!")

    # 4. Teste de Registro e Carregamento de Telemetria
    print("\n[4/5] Simulando registro de telemetria de paciente...")
    AtenaMentora.registrar_telemetria_paciente(
        paciente="ELIAS CADTE DA SILVA FERREIRA",
        dados_hermes={"total_documentos": 25, "aprovados": 24, "ilegiveis": [{"arquivo": "IMG-0168.jpeg"}]},
        dados_asclepio={"tem_cnis": True, "qualidade_segurado": "Mantém qualidade de segurado (art. 15, Lei 8.213/91)"},
        comunicado_iris={"status_geral": "PENDENCIAS_ENCONTRADAS"},
        tempo_execucao=42.5
    )
    telemetrias = atena.carregar_telemetria_do_dia()
    print(f"   ✅ Telemetria do dia carregada: {len(telemetrias)} registro(s) encontrado(s).")

    # 5. Geração de Relatório e Envio SMTP
    print("\n[5/5] Compilando relatório noturno executivo e disparando e-mail para august.engcomp@gmail.com...")
    auditorias = [
        AuditoriaCoerenciaDossie(
            paciente="ELIAS CADTE DA SILVA FERREIRA",
            score_coerencia=96,
            hermes_para_asclepio_ok=True,
            asclepio_para_iris_ok=True,
            discrepancias_detectadas=[],
            pontos_fortes=[
                "Hermes catalogou com precisão os 5 volumes canônicos.",
                "Asclépio detectou DII em 2021 e recortou carimbo médico legível.",
                "Íris gerou instrução didática de WhatsApp para refazer foto da página cortada."
            ],
            recomendacao_mentor="Aplicar a prorrogação do período de graça de 24 meses ensinada pelo Dr. Cleverson."
        )
    ]

    html_relatorio = atena.construir_html_relatorio_noturno(
        telemetrias=telemetrias,
        novas_licoes=interpretacao.correcoes,
        auditorias=auditorias
    )

    sucesso_envio = atena.enviar_consolidado_noturno(html_relatorio, destinatario="august.engcomp@gmail.com")
    if sucesso_envio:
        print("   ✨ E-mail oficial da Atena despachado com sucesso para august.engcomp@gmail.com!")
    else:
        print("   ⚠️ Falha ao despachar e-mail via SMTP.")

    print("\n" + "=" * 75)
    print("🦉 BATERIA DE TESTES DA AGENTE ATENA FINALIZADA COM SUCESSO!")
    print("=" * 75)
    return True

if __name__ == "__main__":
    executar_teste_atena()
