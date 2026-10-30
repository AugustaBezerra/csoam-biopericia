# BioPerícia AI — Ecossistema de Inteligência Médica e Avaliação Biopsicossocial

Plataforma inteligente multiagente para automação pericial, auditoria clínica documental, avaliação biopsicossocial (CIF/OMS e IFBrA/INSS) e geração de laudos em conformidade com a **Resolução CFM nº 2.381/2024**.

---

## 🏛️ Contexto e Parcerias

O projeto nasce da convergência de três frentes estratégicas de inovação em saúde digital no Amazonas:

1. **PIBIT / UFAM (Coordenação & Tech Lead: Augusta Coelho)**:
   * Modelagem normativa e inteligência pericial para a concessão do **Benefício de Prestação Continuada (BPC/LOAS)**.
   * Compilador oficial do Relatório Médico Especializado (CFM 2.381/2024) e registro no **INPI**.
2. **TCC em IA Aplicada à Saúde (Pesquisadora Convidada: Domy)**:
   * Engenharia de agentes cognitivos especializados nas dimensões **Psicológica e Socioassistencial da CIF**.
   * Protocolo de debate e consenso multiagente para ponderação das **41 variáveis do Índice de Funcionalidade Brasileiro (IFBrA)**.
   * Design de Interface (*Warm Tactile UI / Layered Papercraft*) e telas *Human-in-the-Loop*.
3. **Clínica de Saúde Ocupacional e Assistência Médica (CSOAM)**:
   * Campo de testes em ambiente real de produção pericial, eliminando manuseio manual e blindando laudos contra negativas administrativas.

---

## 🤖 Arquitetura do Conselho Pericial Multiagente

```
                          ┌────────────────────────────┐
                          │   DOCUMENTOS DO PACIENTE   │
                          │   (Hermes: Visão e PDFs)   │
                          └─────────────┬──────────────┘
                                        │
           ┌────────────────────────────┴────────────────────────────┐
           ▼                                                         ▼
┌─────────────────────────────────────┐   ┌─────────────────────────────────────┐
│       NÚCLEO MÉDICO & JURÍDICO      │   │     NÚCLEO PSICOSSOCIAL & CONTEXTO  │
│                                     │   │                                     │
│ • Asclépio (Perito Médico)          │   │ • Psique (Psicologia Clínica)       │
│   Funções b e estruturas s da CIF   │   │   Funções mentais b110-b199 e humor │
│   Extração de CIDs e cronologia     │   │                                     │
│                                     │   │ • Héstia (Serviço Social)           │
│ • Têmis (Guardiã Jurídica)          │   │   Atividades d e fatores e da CIF   │
│   Elegibilidade BPC, LOAS e súmulas │   │   Vulnerabilidade e núcleo familiar │
└──────────────────┬──────────────────┘   └──────────────────┬──────────────────┘
                   │                                         │
                   └────────────────────┬────────────────────┘
                                        ▼
                   ┌─────────────────────────────────────────┐
                   │    ORQUESTRADOR DE CONSENSO MULTIAGENTE │
                   │    • Debate interdisciplinar            │
                   │    • Resolução das 41 notas do IFBrA    │
                   │    • Pontuação oficial (0 a 7.584 pts)  │
                   └────────────────────┬────────────────────┘
                                        │
                                        ▼
                   ┌─────────────────────────────────────────┐
                   │    EMISSÃO DO RELATÓRIO CFM 2.381/2024  │
                   │    • PDF Canônico com assinatura digital│
                   └─────────────────────────────────────────┘
```

---

## 📁 Estrutura do Repositório

```text
csoam-biopericia/
├── agentes/               # Todos os agentes de IA, memórias e bases de conhecimento
│   ├── asclepio_agente.py # Agente médico pericial
│   ├── temis_agente.py    # Agente jurídico-previdenciário
│   ├── hermes_agente.py   # Curadoria visual e compilação de PDFs
│   ├── iris_agente.py     # Comunicação humanizada com o paciente
│   ├── atena_agente.py    # Auditoria, supervisão ética e telemetria
│   └── apolo_agente.py    # Comunicação educativa e boletins
├── servicos/              # Conectores externos, automação e agenda
│   └── servico_agenda.py  # Integração com Google Agenda
├── testes/                # Scripts de diagnóstico e testes locais
│   ├── testar_hermes.py
│   ├── testar_atena.py
│   └── testar_conexao_vertex.py
├── docs/                  # Documentações, diretrizes, manuais e diagramas
│   ├── DIRETRIZES_PROJETO_PIBIT_TCC_CSOAM.pdf
│   ├── RELATORIO_EXECUTIVO_PROJETO_CSOAM.pdf
│   └── diagrama_entidade_relacionamento_csoam.png
├── robo_drive.py          # Motor autônomo de vigilância do Google Drive
├── servico_nuvem.py       # Entrypoint 24/7 para contêiner no Google Cloud Run
├── Dockerfile             # Configuração para deploy em produção
├── requirements.txt       # Dependências Python
├── .env.example           # Modelo de variáveis de ambiente
└── README.md              # Documentação principal
```

---

## 🚀 Como Executar Localmente

### 1. Clonar o repositório
```bash
git clone https://github.com/AugustaBezerra/csoam-biopericia.git
cd csoam-biopericia
```

### 2. Configurar o ambiente virtual
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente
Copie o arquivo de exemplo e insira sua chave pessoal do Google Gemini:
```bash
cp .env.example .env
```
*(No arquivo `.env`, preencha `GEMINI_API_KEY` com a chave gerada gratuitamente no [Google AI Studio](https://aistudio.google.com)).*

### 4. Rodar o teste de diagnóstico
```bash
python testes/testar_conexao_vertex.py
python testes/testar_hermes.py
```

---

## ⚖️ Conformidade e Privacidade (LGPD)
Este software opera sob rigorosos padrões éticos e legais:
* Conformidade estrita com a **Lei Geral de Proteção de Dados (LGPD - Lei 13.709/2018)**.
* Anonimização e criptografia em trânsito de registros médicos.
* Validação obrigatória por profissional humano (*Human-in-the-Loop*) antes de qualquer emissão de laudo pericial.
