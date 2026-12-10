# Design System · BioPerícia AI (CSOAM)

Guia de referência visual baseado na identidade do CSOAM e na tela de referência enviada, alinhado com a estrutura funcional de `Exemplo/biopericia-ai-perfis/biopericia-ai/`.

---

## 1. Paleta de Cores

| Token | Hex | Uso principal |
|---|---|---|
| `--bg` | `#F6F3EA` | Fundo geral da aplicação (creme quente / papel natural, **sem** fundo verde escuro) |
| `--paper` | `#FFFDFB` | Fundo de cartões (`.card`, `.kpi`), barra lateral (`.tabbar`) e inputs/botões outline |
| `--forest` | `#006C60` | Cor primária da marca: banners, botões principais, títulos de seção, ícone ativo, avatar |
| `--lime` | `#84A848` | Destaque secundário, borda inferior do banner/KPI 3, indicador semáforo **legível**, foco |
| `--amber` | `#C9A227` | Alerta / em andamento, borda inferior do KPI 2, indicador semáforo **em alerta** |
| `--red` | `#B3261E` | Erro, ação destrutiva, indicador semáforo **ilegível** |
| `--ink` | `#1F2A28` | Texto principal |
| `--muted` | `#5A6965` | Texto secundário, subtítulos, labels auxiliares, ícones inativos |

### Pílulas / Badges de Status
- **Legível / Verde (`.lime`)**: fundo `#E7F1DC`, texto `#365C1A`
- **Em alerta / Em aberto (`.amber`)**: fundo `#F6ECD2`, texto `#765C0C`
- **Ilegível / Erro (`.red`)**: fundo `#F7E1DF`, texto `#B3261E`
- **Neutro (`.muted`)**: fundo `#EDE7E0`, texto `#5A6965`
- **Item ativo na sidebar (`.tab.is-active`)**: fundo `#DFEDE8`, texto `#006C60`

---

## 2. Tipografia

- **Família principal**: `"Segoe UI", system-ui, -apple-system, sans-serif`
- **Hierarquia**:
  - **Banner / Saudação (`h2`)**: `20px–22px`, `font-weight: 700`, cor `#FFFFFF`
  - **Números de KPI (`.kpi b`)**: `28px`, `font-weight: 700`, cor `#006C60`
  - **Títulos de seção (`.section-title`)**: `13px`, `uppercase`, `font-weight: 700`, cor `#006C60`, com linha horizontal `#C9B98F80` à direita
  - **Labels de formulário**: `13px`, `font-weight: 600`, cor `#1F2A28`
  - **Inputs / Selects**: `16px`, `font-weight: 400`
  - **Botões (`.btn`)**: `14px`, `font-weight: 700`
  - **Textos auxiliares / avisos (`small`)**: `12px`, `line-height: 1.6`, cor `#5A6965`

---

## 3. Superfícies, Bordas e Sombras

- **Sombra padrão de cartões (`.card`, `.kpi`)**:
  `inset 0 1px 0 #FFFFFF, 0 3px 0 #D9CFB8, 0 9px 16px #1F2A2817`
- **Banners (`.banner`)**:
  Fundo `#006C60`, texto `#FFFFFF`, `border-radius: 18px`, `padding: 22px 20px`, sombra `0 4px 0 #84A848, 0 10px 18px #00000033`
- **Cartões (`.card`)**:
  `border-radius: 14px`, `padding: 16px`
- **Inputs e Selects**:
  `border: 1px solid #006C6045`, `border-radius: 10px`, fundo `#FFFFFF`, `padding: 10px 12px`
- **Botões (`.btn`)**:
  `border-radius: 13px`, `padding: 13px`, borda `1px solid #006C60`
- **Chips / Abas horizontais (`.chip`)**:
  `border-radius: 99px`, `padding: 9px 14px`, borda `1px solid #006C6045` (ativo: fundo `#006C60`, texto `#FFFFFF`)

---

## 4. Layout e Navegação

- **Mobile (`< 900px`)**:
  - Topbar fixa com logo CSOAM à esquerda e "BioPerícia AI" à direita.
  - Barra de navegação inferior fixa (`.tabbar`) com ícones + rótulos curtos (`Início`, `Pacientes`, `Triagem`, `Perícias`, `Menu`).
- **Desktop (`>= 900px`)**:
  - Sidebar fixa à esquerda (`220px` de largura) com logo CSOAM + "BioPerícia AI" no topo e lista vertical de navegação.
  - Área de conteúdo principal centralizada (`max-width: 1040px`) sobre fundo `#F6F3EA`.

---

## 5. Dinâmicas e Módulos (baseados em `Exemplo/biopericia-ai-perfis`)

1. **Autenticação e Perfis (RBAC)**: Login com e-mail/senha e controle de acesso por perfil (`Médico Perito`, `Psicólogo`, `Assistente Social`, `Recepção / Secretaria`, `Gestor`, `Desenvolvedora`).
2. **Início (Dashboard)**: Banner de saudação, 3 KPIs (`Pacientes`, `Perícias abertas`, `Documentos ilegíveis`), atalhos rápidos (`1. Cadastrar paciente`, `2. Fazer a triagem`, `3. Pareceres e relatórios`) e lista de perícias em aberto.
3. **Pacientes**: Cadastro e listagem de pacientes.
4. **Triagem / Perícias**:
   - Abas por agente/módulo: `Hermes · Documentos`, `Asclépio`, `Têmis`, `Psique`, `Héstia`, `IFBrA`, `Íris`, `Relatórios`.
   - Controle de pastas/etapas (ex.: `Pasta 01 · Em preparação` -> `Mover para 02 · Fila de processamento`).
   - Semáforo de legibilidade de documentos (`legíveis`, `em alerta`, `ilegíveis`) e registro de documentos (categoria, data, páginas).
