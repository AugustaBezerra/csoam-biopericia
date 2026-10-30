#!/usr/bin/env python3
"""
GERADOR DO MANUAL VISUAL DE INSTRUÇÕES PARA AS SECRETÁRIAS (CSOAM)
Gera um PDF elegante e didático com o fluxo de trabalho, boas práticas e regras clínicas.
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
    """Canvas com rodapé personalizado e numeração dinâmica de páginas."""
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
        # Linha separadora do rodapé
        self.setStrokeColor(colors.HexColor('#cfd8dc'))
        self.setLineWidth(0.5)
        self.line(36, 32, 595.27 - 36, 32)
        # Textos
        self.drawString(36, 20, "🏥 CSOAM — Guia Prático Operacional de Triagem Documental com Inteligência Artificial")
        self.drawRightString(595.27 - 36, 20, f"Página {self._pageNumber} de {total_paginas}")
        self.restoreState()

def gerar_manual_pdf(caminho_saida="MANUAL_DE_USO_SECRETARIAS_CSOAM.pdf"):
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
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0d47a1'),
        spaceAfter=4,
        alignment=1 # Centralizado
    )

    estilo_secao = ParagraphStyle(
        'Secao',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#0d47a1'),
        spaceBefore=10,
        spaceAfter=6
    )

    estilo_texto = ParagraphStyle(
        'Texto',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#263238'),
        spaceAfter=4
    )

    estilo_tabela_header = ParagraphStyle(
        'TabHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
        alignment=1
    )

    estilo_tabela_cell = ParagraphStyle(
        'TabCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#263238')
    )

    estilo_card = ParagraphStyle(
        'CardText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#1b5e20')
    )

    elementos = []

    # 1. Cabeçalho Principal com Banner
    banner_data = [
        [
            Paragraph("🏥 <b>MANUAL OPERACIONAL DA SECRETÁRIA</b><br/><font size='10' color='#37474f'>Sistema Autônomo de Triagem e Auditoria Médica por Inteligência Artificial (CSOAM)</font>", estilo_titulo)
        ]
    ]
    tabela_banner = Table(banner_data, colWidths=[523.27])
    tabela_banner.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#e8eaf6')),
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#1a237e')),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 14),
        ('RIGHTPADDING', (0,0), (-1,-1), 14),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    elementos.append(tabela_banner)
    elementos.append(Spacer(1, 10))

    # 2. Apresentação Amigável
    intro_p = Paragraph(
        "Olá, <b>Augusta e Aldrya</b>! Este guia foi feito para facilitar o seu dia a dia na clínica. "
        "A partir de agora, vocês <b>não precisam mais</b> virar fotos deitadas no computador, decifrar caligrafias "
        "médicas difíceis nem juntar dezenas de páginas manualmente em PDFs. O nosso <b>Robô Inteligente</b> faz todo esse "
        "trabalho pesado sozinho na nuvem 24 horas por dia. Veja abaixo como usá-lo em apenas 3 passos simples!",
        estilo_texto
    )
    elementos.append(intro_p)
    elementos.append(Spacer(1, 8))

    # 3. O Fluxo das 4 Pastas (Tabela Didática)
    elementos.append(Paragraph("📂 O FLUXO DE TRABALHO DAS 4 PASTAS NO GOOGLE DRIVE", estilo_secao))

    pastas_data = [
        [
            Paragraph("<b>Pasta no Google Drive</b>", estilo_tabela_header),
            Paragraph("<b>O que você faz?</b>", estilo_tabela_header),
            Paragraph("<b>O que o Robô faz?</b>", estilo_tabela_header)
        ],
        [
            Paragraph("<b>📁 01_EM_PREPARACAO</b><br/><font color='#546e7a' size='7'>Área de Rascunho Livre</font>", estilo_tabela_cell),
            Paragraph("• Crie a pasta do paciente com o nome dele (ex: <i>MARIA DA SILVA</i>).<br/>• Suba as fotos do celular e PDFs com calma no seu tempo.", estilo_tabela_cell),
            Paragraph("<b>O robô NÃO mexe aqui!</b> Você pode adicionar ou apagar fotos tranquilamente sem pressa.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>📁 02_FILA_PROCESSAR</b><br/><font color='#b71c1c' size='7'><b>Gatilho do Robô</b></font>", estilo_tabela_cell),
            Paragraph("• Quando terminar de subir todos os documentos do paciente, <b>arraste a pasta dele para cá</b>.", estilo_tabela_cell),
            Paragraph("<b>O robô vigia esta pasta a cada 10 min!</b> Ele baixa os arquivos, desvira as fotos, audita a legibilidade e monta os PDFs.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>📁 03_PACIENTES_ORGANIZADOS</b><br/><font color='#1b5e20' size='7'>Resultado Final do Dr.</font>", estilo_tabela_cell),
            Paragraph("• <b>Pronto para a consulta!</b> Abra esta pasta para acessar o prontuário final ou enviar para o médico.", estilo_tabela_cell),
            Paragraph("O robô entrega aqui a pasta com os <b>5 PDFs Oficiais consolidados</b> em ordem cronológica + o <b>Relatório de Auditoria</b>.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>📁 04_ARQUIVADOS_BRUTOS</b><br/><font color='#37474f' size='7'>Histórico Seguro</font>", estilo_tabela_cell),
            Paragraph("• Nenhuma ação necessária. Fica guardado como cópia de segurança caso precise consultar a foto original.", estilo_tabela_cell),
            Paragraph("O robô move as fotos brutas para cá automaticamente para <b>limpar a fila</b> e deixá-la sempre pronta para o próximo.", estilo_tabela_cell)
        ]
    ]

    tabela_pastas = Table(pastas_data, colWidths=[140, 190, 193.27])
    tabela_pastas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0d47a1')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#b0bec5')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9fa')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    elementos.append(tabela_pastas)
    elementos.append(Spacer(1, 10))

    # 4. Os 5 PDFs Oficiais do Médico
    elementos.append(Paragraph("📑 OS 5 PDFS OFICIAIS EXIGIDOS PELO MÉDICO", estilo_secao))
    elementos.append(Paragraph(
        "O robô agrupa rigorosamente todas as páginas em até <b>5 arquivos consolidados</b>, "
        "sempre organizados em <b>ordem cronológica (do mais antigo para o mais recente)</b>:",
        estilo_texto
    ))

    categorias_data = [
        [Paragraph("<b>Nome do PDF Oficial</b>", estilo_tabela_header), Paragraph("<b>Quais documentos entram neste PDF?</b>", estilo_tabela_header)],
        [
            Paragraph("<b>0. FICHA_PERICIAL_SINTETICA.pdf</b><br/><font color='#006699' size='6.5'><b>Gerado pelo Asclépio</b></font>", estilo_tabela_cell),
            Paragraph("<b>Ficha clínica e previdenciária executiva (1 a 2 págs):</b> Linha do tempo dos CIDs, histórico do CNIS, inconsistências e recortes visuais (prints) de carimbos e laudos.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>1. LAUDOS E RELATÓRIOS.pdf</b>", estilo_tabela_cell),
            Paragraph("Laudos médicos, relatórios multidisciplinares (psicologia, fisioterapia, fonoaudiologia), atestados com CID e relatórios sociais.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>2. RECEITAS MÉDICAS.pdf</b>", estilo_tabela_cell),
            Paragraph("Receitas médicas simples, receituários de controle especial (azul e branca), prescrições de uso contínuo.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>3. EXAMES.pdf</b>", estilo_tabela_cell),
            Paragraph("Exames de sangue, laboratoriais, laudos de ultrassonografia, raio-X, ressonâncias, tomografias e audiometrias.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>4. INSS.pdf</b>", estilo_tabela_cell),
            Paragraph("Extratos previdenciários (CNIS), comunicados de decisão (concessão/indeferimento), laudos de perícia médica federal.", estilo_tabela_cell)
        ],
        [
            Paragraph("<b>5. OUTROS.pdf</b>", estilo_tabela_cell),
            Paragraph("Documentos pessoais (RG, CPF, CNH), comprovantes de residência, fichas de frequência, termos e encaminhamentos diversos.", estilo_tabela_cell)
        ]
    ]

    tabela_cat = Table(categorias_data, colWidths=[160, 363.27])
    tabela_cat.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#00695c')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#b2dfdb')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f1f8f6')]),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    elementos.append(tabela_cat)
    elementos.append(Spacer(1, 10))

    # 5. O Semáforo da Auditoria e Pendências
    elementos.append(Paragraph("🚦 O SEMÁFORO DA AUDITORIA CLÍNICA (COMO FUNCIONAM AS CORES)", estilo_secao))

    semaforo_data = [
        [
            Paragraph("<b>Status da IA</b>", estilo_tabela_header),
            Paragraph("<b>Significado Clínico</b>", estilo_tabela_header),
            Paragraph("<b>O que o Robô faz com o documento?</b>", estilo_tabela_header)
        ],
        [
            Paragraph("🟢 <b>LEGÍVEL</b>", estilo_tabela_cell),
            Paragraph("Foto nítida, texto, carimbo e data perfeitamente visíveis.", estilo_tabela_cell),
            Paragraph("<b>Incluído diretamente no PDF final</b> na posição cronológica correta.", estilo_tabela_cell)
        ],
        [
            Paragraph("🟡 <b>PARCIALMENTE LEGÍVEL</b>", estilo_tabela_cell),
            Paragraph("Texto legível, mas com ressalvas leves (ex: carimbo um pouco fraco, leve sombra ou dobra no papel).", estilo_tabela_cell),
            Paragraph("<b>Incluído no PDF final</b>, mas anotado com aviso amarelo no <i>Relatório de Auditoria</i> para o Dr. conferir.", estilo_tabela_cell)
        ],
        [
            Paragraph("🔴 <b>ILEGÍVEL</b>", estilo_tabela_cell),
            Paragraph("Texto borrado, reflexo de flash cobrindo remédios, documento cortado ou caligrafia impossível de ler.", estilo_tabela_cell),
            Paragraph("<b>NÃO ENTRA NO PDF!</b> O robô protege o médico: move a foto para a pasta <code>PENDENCIAS_PEDIR_AO_PACIENTE/</code> para você pedir nova foto.", estilo_tabela_cell)
        ]
    ]

    tabela_sem = Table(semaforo_data, colWidths=[120, 180, 223.27])
    tabela_sem.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#37474f')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cfd8dc')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#fafafa')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    elementos.append(tabela_sem)
    elementos.append(Spacer(1, 10))

    # 6. Dicas de Ouro para Tirar Fotos com Smartphone
    elementos.append(Paragraph("📸 DICAS DE OURO PARA DIGITALIZAÇÃO COM O CELULAR", estilo_secao))

    dicas_texto = [
        "<b>1. Não se preocupe se a foto sair deitada ou de cabeça para baixo:</b> O robô usa visão computacional para desvirar automaticamente todas as páginas na vertical antes de montar o PDF.",
        "<b>2. Evite sombras do próprio celular:</b> Posicione a folha perto de uma janela ou fonte de luz lateral para que o seu corpo ou aparelho não faça sombra em cima do texto médico.",
        "<b>3. Enquadre a folha inteira:</b> Cuidado para o seu polegar não cobrir a data, a assinatura ou o número de registro (CRM) do médico emissor.",
        "<b>4. Fotos duplicadas:</b> Se o paciente enviar a mesma receita duas vezes pelo WhatsApp, não precisa se preocupar em apagar: o robô detecta cópias idênticas e descarta a duplicata automaticamente."
    ]

    for d in dicas_texto:
        p_dica = Paragraph(f"• {d}", estilo_texto)
        elementos.append(p_dica)
    elementos.append(Spacer(1, 8))

    # 7. Resumo Prático em 3 Passos (Card Destacado)
    resumo_box = [
        [
            Paragraph(
                "<b>⚡ RESUMO ULTRA RÁPIDO DO SEU DIA A DIA:</b><br/>"
                "<b>Passo 1:</b> Crie a pasta do paciente em <code>01_EM_PREPARACAO</code> e suba os arquivos.<br/>"
                "<b>Passo 2:</b> Quando terminar tudo, arraste a pasta para <code>02_FILA_PROCESSAR</code>.<br/>"
                "<b>Passo 3:</b> Em 3 a 5 minutos, pegue os PDFs perfeitos prontos em <code>03_PACIENTES_ORGANIZADOS</code>!",
                estilo_card
            )
        ]
    ]
    tabela_resumo = Table(resumo_box, colWidths=[523.27])
    tabela_resumo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#e8f5e9')),
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#2e7d32')),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    elementos.append(tabela_resumo)

    # Constrói o PDF com o Canvas Numerado
    doc.build(elementos, canvasmaker=NumberedCanvas)
    print(f"✅ Manual PDF gerado com sucesso em: {caminho_saida}")

if __name__ == "__main__":
    gerar_manual_pdf()
