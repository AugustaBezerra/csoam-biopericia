# Backend em Nuvem · BioPerícia AI (CSOAM)

Este módulo roda **100% em nuvem** (Google Cloud Run), sem depender de execução no computador local.

## Arquitetura
- **Firebase (Firestore + Storage + Auth)**: mantém o site atualizado em tempo real (`onSnapshot`).
- **Google Drive**: cofre/espelho oficial dos documentos dos pacientes e das memórias/relatórios dos agentes.
- **Agentes (`agentes/`)**:
  - Ativos: `hermes_agente.py`, `asclepio_agente.py`, `temis_agente.py`, `iris_agente.py`, `atena_agente.py`, `apolo_agente.py`.
  - Placeholders para a Domy implementar via Git: `psique_agente.py` e `hestia_agente.py`.

## Arquivo principal
- `backend/firebase_worker.py`: inicializa o `firebase-admin` e orquestra a triagem e o espelhamento Firestore ↔ Drive.
