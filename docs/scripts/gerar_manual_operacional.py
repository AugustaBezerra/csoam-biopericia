#!/usr/bin/env python3
"""
GERADOR DO GUIA PRÁTICO OPERACIONAL DO USUÁRIO & MULTI-AGENTES DE IA (CSOAM)
Documento 100% institucional, didático e completo.
Abrange o fluxo das 4 pastas, os 5 agentes de IA (Hermes, Asclépio, Têmis, Íris e Atena)
e os canais de interação humana via e-mail.
"""

import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """Canvas com rodapé padronizado e numeração de páginas."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_paginas = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_footer(num_paginas)
            super().showPage()
        super().save()

    def draw_footer(self, total_paginas):
        self.saveState()
        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#607d8b'))
        self.setStrokeColor(colors.HexColor('#cfd8dc'))
        self.setLineWidth(0.5)
        self.line(36, 32, 595.27 - 36, 32)
        self.drawString(36, 20, "🏥 CSOAM — Guia Prático Operacional de Triagem Documental & Inteligência Artificial")
        self.drawRightString(595.27 - 36, 20, f"Página {self._pageNumber} de {total_paginas}")
        self.restoreState()


def gerar_manual_pdf(caminho_saida="GUIA_OPERACIONAL_TRIAGEM_CSOAM.pdf"):
    doc = SimpleDocTemplate(
        caminho_saida,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=46
    )

    styles = getSampleStyleSheet()

    # Estilos Tipográficos
    estilo_titulo = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=15.5,
        leading=19,
        textColor=colors.HexColor('#0d47a1'),
        spaceAfter=3,
        alignment=1
    )

    estilo_secao = ParagraphStyle(
        'Secao',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14.5,
        textColor=colors.HexColor('#0d47a1'),
        spaceBefore=8,
        spaceAfter=5
    )

    estilo_texto = ParagraphStyle(
        'Texto',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#263238'),
        spaceAfter=4
    )

    estilo_texto_bold = ParagraphStyle(
        'TextoBold',
        parent=estilo_texto,
        fontName='Helvetica-Bold'
    )

    estilo_tabela_header = ParagraphStyle(
        'TabHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.white,
        alignment=1
    )

    estilo_tabela_cell = ParagraphStyle(
        'TabCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.8,
        leading=10.5,
        textColor=colors.HexColor('#263238')
    )

    estilo_card = ParagraphStyle(
        'CardText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.2,
        leading=11.5,
        textColor=colors.HexColor('#1b5e20')
    )

    elementos = []

    # 1. Cabeçalho Principal com Banner Institucional
    banner_data = [
        [
            Paragraph(
                "🏥 <b>GUIA PRÁTICO OPERACIONAL DO USUÁRIO & MULTI-AGENTES DE IA</b><br/>"
                "<font size='9.5' color='#37474f'>Clínica de Saúde Ocupacional e Assistência Médica (CSOAM) • Operação 24/7 em Nuvem</font>",
                estilo_titulo
            )
        ]
    ]
    tabela_banner = Table(banner_data, colWidths=[523.27])
    tabela_banner.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#e8eaf6')),
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#1a237e')),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    elementos.append(tabela_banner)
    elementos.append(Spacer(1, 6))

    # Apresentação do Sistema
    intro_p = Paragraph(
        "Este manual destina-se a <b>médicos peritos, assistentes sociais, secretárias e operadores</b> da CSOAM. "
        "A clínica opera com um ecossistema autônomo de <b>5 Agentes de Inteligência Artificial Especializados</b> hospedados "
        "24 horas por dia na nuvem (Google Cloud Run / Vertex AI). O sistema organiza documentos, audita legibilidade, cruza "
        "a clínica com leis previdenciárias e redige laudos e comunicados, dispensando tarefas manuais repetitivas.",
        estilo_texto
    )
    elementos.append(intro_p)
    elementos.append(Spacer(1, 4))

    # 2. Quem é Quem: A Equipe dos 5 Agentes de IA da CSOAM
    elementos.append(Paragraph("🤖 QUEM É QUEM: OS 5 AGENTES DE IA DA CLÍNICA", estilo_secao))

    agentes_data = [
        [
            Paragraph("<b>Agente de IA</b>", estilo_tabela_header),
            Paragraph("<b>Missão & Especialidade</b>", estilo_tabela_header),
            Paragraph("<b>O que ele faz na prática?</b>", estilo_tabela_header),
            Paragraph("<b>Entrega Oficial</b>", estilo_tabela_header)
        ],
        [
            Paragraph("🏛️ <b>HERMES</b><br/><font color='#546e7a' size='6.5'>Arquivista Clínico</font>", estilo_tabela_cell),
            Paragraph("Curadoria documental, biblioteconomia e auditoria de legibilidade.", estilo_tabela_cell),
            Paragraph("• Desvira fotos de cabeça para baixo automaticamente.<br/>• Elimina duplicatas idênticas.<br/>• Aplica semáforo de legibilidade (🟢, 🟡, 🔴).", estilo_tabela_cell),
            Paragraph("Gera os <b>5 PDFs Canônicos</b> (Laudos, Exames, Receitas, INSS, Outros) e o <i>Relatório de Auditoria</i>.", estilo_tabela_cell)
        ],
        [
            Paragraph("⚕️ <b>ASCLÉPIO</b><br/><font color='#006699' size='6.5'>Cronista Pericial</font>", estilo_tabela_cell),
            Paragraph("Braço direito do médico perito para síntese clínica e consistência pericial.", estilo_tabela_cell),
            Paragraph("• Monta a linha do tempo cronológica com CIDs e CRMs.<br/>• Analisa o CNIS e período de graça (Art. 15 Lei 8.213).<br/>• Aponta divergências e sugere perguntas para a consulta.", estilo_tabela_cell),
            Paragraph("Estrutura a base clínica da <b>0. FICHA_PERICIAL_SINTETICA.pdf</b> e recorta prints de evidências.", estilo_tabela_cell)
        ],
        [
            Paragraph("⚖️ <b>TÊMIS</b><br/><font color='#b71c1c' size='6.5'>Justiça & Previdência</font>", estilo_tabela_cell),
            Paragraph("Consultora jurídico-previdenciária de apoio ao laudo médico pericial.", estilo_tabela_cell),
            Paragraph("• Enquadra na legislação (Lei 8.213/91, Dec. 3.048/99, Súmula 47 TNU, LOAS).<br/>• Define a <i>'jogada de informação'</i> do laudo.<br/>• Alerta contra armadilhas e indeferimentos do perito do INSS.", estilo_tabela_cell),
            Paragraph("Incorpora a seção de <b>Estratégia Previdenciária</b> na Ficha 0, indicando o melhor benefício (B94, B31, B32, LOAS).", estilo_tabela_cell)
        ],
        [
            Paragraph("🌈 <b>ÍRIS</b><br/><font color='#7b1fa2' size='6.5'>Mensageira & Acolhimento</font>", estilo_tabela_cell),
            Paragraph("Comunicação executiva da clínica e redação humanizada para o paciente.", estilo_tabela_cell),
            Paragraph("• Dispara e-mail de notificação à equipe ao concluir a triagem.<br/>• Redige mensagem de WhatsApp pronta para a secretária.<br/>• Monta o checklist documental que o paciente deve levar ao INSS.", estilo_tabela_cell),
            Paragraph("Notificações em tempo real por e-mail e minutas de comunicação de WhatsApp.", estilo_tabela_cell)
        ],
        [
            Paragraph("🦉 <b>ATENA</b><br/><font color='#004d40' size='6.5'>Mentora & Auditora</font>", estilo_tabela_cell),
            Paragraph("Supervisão de qualidade, meta-auditoria e aprendizado contínuo da clínica.", estilo_tabela_cell),
            Paragraph("• Escuta 24h as respostas de e-mail enviadas pela equipe.<br/>• Quando o médico/secretária aponta um erro, ela aprende a regra.<br/>• Atualiza a memória de Hermes, Asclépio e Têmis instantaneamente.", estilo_tabela_cell),
            Paragraph("Disparo de balanços consolidados de qualidade e auto-evolução das regras da clínica.", estilo_tabela_cell)
        ]
    ]

    tabela_agentes = Table(agentes_data, colWidths=[80, 120, 185, 138.27])
    tabela_agentes.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0d47a1')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#b0bec5')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    elementos.append(tabela_agentes)
    elementos.append(Spacer(1, 8))

    # 3. O Fluxo de Trabalho das 4 Pastas no Google Drive
    elementos.append(Paragraph("📂 O FLUXO DE TRABALHO DAS 4 PASTAS NO GOOGLE DRIVE", estilo_secao))

    pastas_data = [
        [
            Paragraph("<b>Pasta no Google Drive</b>", estilo_tabela_header),
            Paragraph("<b>Ação do Operador / Secretária</b>", estilo_tabela_header),
            Paragraph("<b>Execução Automática dos Agentes</b>", estilo_tabela_header)
        ],
        [
            Paragraph("<b>📁 01_EM_PREPARACAO</b><br/><font color='#546e7a' size='6.5'>Área de Rascunho / Inserção</font>", estilo_tabela_cell),
            Paragraph("• Crie a pasta do paciente utilizando o nome completo (ex: <i>MARIA DA SILVA</i>).<br/>• Suba fotos e PDFs com calma à medida que forem chegando.", estilo_tabela_cell),
            Paragraph("<b>Os robôs NÃO mexem aqui!</b> A secretária pode adicionar, conferir ou trocar fotos livremente sem risco de disparo antecipado.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>📁 02_FILA_PROCESSAR</b><br/><font color='#b71c1c' size='6.5'><b>Gatilho de Execução</b></font>", estilo_tabela_cell),
            Paragraph("• Quando todos os documentos do paciente estiverem reunidos, <b>arraste a pasta dele para cá</b>.", estilo_tabela_cell),
            Paragraph("<b>Gatilho imediato em nuvem!</b> Hermes, Asclépio e Têmis assumem o dossiê: desviram páginas, auditam, traçam a tese jurídica e compilam os PDFs.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>📁 03_PACIENTES_ORGANIZADOS</b><br/><font color='#1b5e20' size='6.5'>Prontuário Final da Consulta</font>", estilo_tabela_cell),
            Paragraph("• Abra esta pasta para a consulta médica ou atendimento social. Tudo pronto e padronizado.", estilo_tabela_cell),
            Paragraph("Entrega da pasta com a <b>Ficha 0 (Asclépio+Têmis)</b>, os <b>5 PDFs Canônicos</b> em ordem cronológica e o <b>Relatório de Auditoria</b>.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>📁 04_ARQUIVADOS_BRUTOS</b><br/><font color='#37474f' size='6.5'>Backup Histórico Seguro</font>", estilo_tabela_cell),
            Paragraph("• Nenhuma ação necessária. As fotos originais permanecem salvas para resguardo jurídico.", estilo_tabela_cell),
            Paragraph("O robô move as fotos brutas para cá automaticamente ao concluir a triagem, mantendo a fila sempre vazia e limpa.", estilo_tabela_cell)
        ]
    ]

    tabela_pastas = Table(pastas_data, colWidths=[130, 195, 198.27])
    tabela_pastas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0d47a1')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#b0bec5')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    elementos.append(tabela_pastas)
    elementos.append(Spacer(1, 8))

    # 4. Os Documentos Oficiais Entregues no Prontuário
    elementos.append(Paragraph("📑 OS ARQUIVOS OFICIAIS ENTREGUES NA PASTA DO PACIENTE", estilo_secao))

    categorias_data = [
        [Paragraph("<b>Arquivo Oficial</b>", estilo_tabela_header), Paragraph("<b>Responsável</b>", estilo_tabela_header), Paragraph("<b>Conteúdo Abrangido</b>", estilo_tabela_header)],
        [
            Paragraph("<b>0. FICHA_PERICIAL_SINTETICA.pdf</b>", estilo_tabela_cell),
            Paragraph("<font color='#006699'><b>Asclépio + Têmis</b></font>", estilo_tabela_cell),
            Paragraph("<b>Sumário Executivo Pré-Perícia (2 páginas A4):</b><br/>• Dados cadastrais, última contribuição e qualidade de segurado (CNIS).<br/>• Linha do tempo de diagnósticos, CIDs e conclusões de incapacidade.<br/>• Red flags / divergências e perguntas estratégicas para a perícia.<br/>• <b>Estratégia Previdenciária Têmis:</b> Benefício sugerido (B94, B31, B32, LOAS), fundamentação legal (leis/súmulas), jogada de informação para o laudo e armadilhas do perito do INSS combatidas.<br/>• Recortes visuais nítidos de laudos e carimbos médicos.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>1. LAUDOS E RELATÓRIOS.pdf</b>", estilo_tabela_cell),
            Paragraph("Hermes", estilo_tabela_cell),
            Paragraph("Laudos periciais, relatórios multidisciplinares (psicologia, fisioterapia, fonoaudiologia, terapia ocupacional), atestados com CID e relatórios sociais.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>2. RECEITAS MÉDICAS.pdf</b>", estilo_tabela_cell),
            Paragraph("Hermes", estilo_tabela_cell),
            Paragraph("Receitas médicas simples, receituários de controle especial (azul e branca), prescrições ambulatoriais e tratamentos de uso contínuo.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>3. EXAMES.pdf</b>", estilo_tabela_cell),
            Paragraph("Hermes", estilo_tabela_cell),
            Paragraph("Exames laboratoriais, laudos de radiografias, ultrassonografias, tomografias, ressonâncias magnéticas, audiometrias e biópsias.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>4. INSS.pdf</b>", estilo_tabela_cell),
            Paragraph("Hermes", estilo_tabela_cell),
            Paragraph("Extratos previdenciários (CNIS), comunicados de decisão do INSS (concessão ou indeferimento), laudos SABI e guias de recolhimento GPS.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>5. OUTROS.pdf</b>", estilo_tabela_cell),
            Paragraph("Hermes", estilo_tabela_cell),
            Paragraph("Documentos civis (RG, CPF, CNH), comprovantes de residência, fichas de frequência/comparecimento e termos de consentimento.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>RELATORIO_AUDITORIA_HUMANA.pdf</b>", estilo_tabela_cell),
            Paragraph("Hermes + Atena", estilo_tabela_cell),
            Paragraph("Certidão de auditoria documental atestando o total de páginas aprovadas, legibilidade e confirmação de conformidade da triagem.", estilo_tabela_cell)
        ]
    ]

    tabela_cat = Table(categorias_data, colWidths=[140, 85, 298.27])
    tabela_cat.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#00695c')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#b2dfdb')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f1f8f6')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    elementos.append(tabela_cat)
    elementos.append(Spacer(1, 8))

    # 5. Comunicação com Íris e Atena por E-mail (Seção Solicitada)
    elementos.append(Paragraph("✉️ COMO SE COMUNICAR COM A ÍRIS E A ATENA POR E-MAIL", estilo_secao))

    intro_email = Paragraph(
        "A equipe da clínica não precisa acessar códigos, servidores ou terminais para instruir a Inteligência Artificial. "
        "Toda a comunicação ocorre <b>diretamente respondendo aos e-mails que a clínica já recebe</b>.",
        estilo_texto
    )
    elementos.append(intro_email)
    elementos.append(Spacer(1, 4))

    comunicacao_box = [
        [
            Paragraph("<b>Endereço Central de E-mail da IA:</b>", estilo_texto_bold),
            Paragraph("<font color='#0d47a1' size='9'><b>iris.mensageira.csoam@gmail.com</b></font>", estilo_texto_bold)
        ],
        [
            Paragraph("<b>Como Aldrya / Dr. Cleverson acionam?</b>", estilo_texto_bold),
            Paragraph("Basta clicar em <b>'Responder' (Reply)</b> em qualquer notificação de paciente recebida.", estilo_texto)
        ]
    ]
    tabela_com = Table(comunicacao_box, colWidths=[180, 343.27])
    tabela_com.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#ede7f6')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#512da8')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    elementos.append(tabela_com)
    elementos.append(Spacer(1, 6))

    interacoes_data = [
        [
            Paragraph("<b>O que você deseja fazer?</b>", estilo_tabela_header),
            Paragraph("<b>Quem responde?</b>", estilo_tabela_header),
            Paragraph("<b>Exemplo prático do que você pode escrever no e-mail</b>", estilo_tabela_header),
            Paragraph("<b>O que acontece em seguida?</b>", estilo_tabela_header)
        ],
        [
            Paragraph("<b>Tirar dúvida ou pedir mensagem de WhatsApp</b>", estilo_tabela_cell),
            Paragraph("🌈 <b>Íris</b><br/><font color='#7b1fa2' size='6.5'>Mensageira</font>", estilo_tabela_cell),
            Paragraph("<i>'Íris, como peço para a Dona Maria enviar a foto da receita sem deixá-la ansiosa?'</i><br/>ou<br/><i>'Íris, melhore esse texto de WhatsApp para ficar mais curto e formal.'</i>", estilo_tabela_cell),
            Paragraph("A Íris responde o e-mail em instantes trazendo a mensagem polida, acolhedora e pronta para copiar e colar no WhatsApp.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>Ensinar nova regra médica ou corrigir um erro</b>", estilo_tabela_cell),
            Paragraph("🦉 <b>Atena</b><br/><font color='#004d40' size='6.5'>Mentora</font>", estilo_tabela_cell),
            Paragraph("<i>'Atena, laudo de medicina do trabalho deve ser catalogado na pasta 1 (Laudos) e não na 5.'</i><br/>ou<br/><i>'Atena, todo paciente com artrodese deve ter pergunta sobre dor neuropática.'</i>", estilo_tabela_cell),
            Paragraph("Atena processa semanticamente sua instrução, <b>grava na memória permanente</b> de Hermes, Asclépio e Têmis e responde confirmando a assimilação da regra.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>Solicitar balanço consolidado ou relatório</b>", estilo_tabela_cell),
            Paragraph("🦉 <b>Atena</b><br/><font color='#004d40' size='6.5'>Auditora</font>", estilo_tabela_cell),
            Paragraph("<i>'Atena, me envie o balanço consolidado de hoje.'</i><br/>ou<br/><i>'Atena, envie o relatório das auditorias desta semana.'</i>", estilo_tabela_cell),
            Paragraph("Atena compila todas as telemetrias de pacientes atendidos, métricas de legibilidade e pendências e dispara o relatório executivo completo no seu e-mail.", estilo_tabela_cell)
        ]
    ]

    tabela_inter = Table(interacoes_data, colWidths=[110, 75, 185, 153.27])
    tabela_inter.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#4a148c')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#d1c4e9')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f3e5f5')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    elementos.append(tabela_inter)
    elementos.append(Spacer(1, 8))

    # 6. Semáforo de Legibilidade & Boas Práticas de Foto
    elementos.append(Paragraph("🚦 O SEMÁFORO DA AUDITORIA CLÍNICA (CRITÉRIOS DE QUALIDADE)", estilo_secao))

    semaforo_data = [
        [
            Paragraph("<b>Classificação da IA</b>", estilo_tabela_header),
            Paragraph("<b>Condição do Documento</b>", estilo_tabela_header),
            Paragraph("<b>Tratamento pelo Sistema</b>", estilo_tabela_header)
        ],
        [
            Paragraph("🟢 <b>LEGÍVEL</b>", estilo_tabela_cell),
            Paragraph("Documento nítido, cabeçalho, carimbo, assinatura e data perfeitamente identificáveis.", estilo_tabela_cell),
            Paragraph("<b>Aprovado e inserido no PDF oficial</b> na sua posição cronológica exata.", estilo_tabela_cell)
        ],
        [
            Paragraph("🟡 <b>PARCIALMENTE LEGÍVEL</b>", estilo_tabela_cell),
            Paragraph("Conteúdo legível, mas com alertas leves (ex: carimbo desbotado, leve sombra ou dobra no papel).", estilo_tabela_cell),
            Paragraph("<b>Inserido no PDF oficial</b>, porém registrado em destaque amarelo no <i>Relatório de Auditoria</i> para conferência.", estilo_tabela_cell)
        ],
        [
            Paragraph("🔴 <b>ILEGÍVEL</b>", estilo_tabela_cell),
            Paragraph("Imagem desfocada, corte de trechos cruciais, reflexos de iluminação cobrindo dados ou caligrafia inacessível.", estilo_tabela_cell),
            Paragraph("<b>NÃO ENTRA NO PRONTUÁRIO!</b> O sistema separa o arquivo na pasta <code>PENDENCIAS_PEDIR_AO_PACIENTE/</code> para nova captura.", estilo_tabela_cell)
        ]
    ]

    tabela_sem = Table(semaforo_data, colWidths=[120, 180, 223.27])
    tabela_sem.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#37474f')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cfd8dc')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#fafafa')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    elementos.append(tabela_sem)
    elementos.append(Spacer(1, 8))

    # 7. Resumo Prático Operacional (Card Destacado)
    resumo_box = [
        [
            Paragraph(
                "<b>⚡ RESUMO OPERACIONAL EM 4 PASSOS:</b><br/>"
                "<b>1. Inserção:</b> Crie a pasta do paciente em <code>01_EM_PREPARACAO</code> e faça o upload das fotos com calma.<br/>"
                "<b>2. Disparo:</b> Ao concluir o envio, arraste a pasta para <code>02_FILA_PROCESSAR</code> (a nuvem assume tudo).<br/>"
                "<b>3. Prontuário:</b> Acesse <code>03_PACIENTES_ORGANIZADOS</code> para ver a Ficha 0 com a Têmis e os 5 PDFs em ordem cronológica.<br/>"
                "<b>4. Gestão & Comunicação:</b> Responda o e-mail da <b>Íris</b> para tirar dúvidas de mensagem ou ensinar novas regras à <b>Atena</b>.",
                estilo_card
            )
        ]
    ]
    tabela_resumo = Table(resumo_box, colWidths=[523.27])
    tabela_resumo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#e8f5e9')),
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#2e7d32')),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    elementos.append(tabela_resumo)

    # Constrói o PDF
    doc.build(elementos, canvasmaker=NumberedCanvas)
    print(f"✅ Guia Operacional PDF atualizado com sucesso em: {caminho_saida}")

if __name__ == "__main__":
    gerar_manual_pdf()

