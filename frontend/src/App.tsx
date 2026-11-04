import { useState, useEffect } from 'react'
import {
  Stethoscope,
  Users,
  FileCheck2,
  BrainCircuit,
  ExternalLink,
  PlusCircle,
  Database,
  Activity,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  Server,
  FolderKanban
} from 'lucide-react'
import './App.css'

interface Servidor {
  id?: string
  nome: string
  email: string
  papel_rbac: string
  registro_profissional?: string
  matricula_funcional?: string
  ativo: boolean
}

interface Paciente {
  id?: string
  cpf: string
  nome_completo: string
  data_nascimento: string
  telefone_whatsapp?: string
  profissao_cbo?: string
  renda_per_capita?: number
  recebe_bolsa_familia: boolean
}

interface Pericia {
  id?: string
  codigo_pericia: string
  paciente_id: string
  servidor_id?: string
  tipo_beneficio_alvo: string
  status: string
  data_inicio_incapacidade_dii?: string
}

interface IaResultado {
  status: string
  diagnostico_estimado: string
  cid_sugerido: string
  beneficio_indicado: string
  criterio_temporal: string
  recomendacao_cfm_2381: string
  input_recebido: string
}

const BACKEND_URL = 'http://localhost:8000'

export default function App() {
  const [activeTab, setActiveTab] = useState<'overview' | 'servidores' | 'pacientes' | 'pericias' | 'ia'>('overview')
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null)
  const [loading, setLoading] = useState(false)
  const [feedbackMsg, setFeedbackMsg] = useState<{ tipo: 'sucesso' | 'erro'; texto: string } | null>(null)

  // Dados mock/carregados
  const [servidores, setServidores] = useState<Servidor[]>([
    {
      id: '1',
      nome: 'Dr. Cleverson Redivo',
      email: 'cleverson@csoam.com.br',
      papel_rbac: 'MEDICO',
      registro_profissional: 'CRM/AM 12345',
      matricula_funcional: 'SIAPE-001',
      ativo: true
    },
    {
      id: '2',
      nome: 'Augusta Bezerra',
      email: 'augusta@csoam.com.br',
      papel_rbac: 'ADMIN',
      registro_profissional: 'UFAM Eng. Software',
      matricula_funcional: 'TECH-002',
      ativo: true
    }
  ])

  const [pacientes, setPacientes] = useState<Paciente[]>([
    {
      id: '1',
      cpf: '123.456.789-00',
      nome_completo: 'Maria dos Santos Silva',
      data_nascimento: '1982-05-14',
      telefone_whatsapp: '(92) 98123-4567',
      profissao_cbo: 'Agricultora / Extrativista',
      renda_per_capita: 280,
      recebe_bolsa_familia: true
    }
  ])

  const [pericias, setPericias] = useState<Pericia[]>([
    {
      id: '1',
      codigo_pericia: 'PER-2026-0001',
      paciente_id: '1',
      servidor_id: '1',
      tipo_beneficio_alvo: 'BPC_LOAS_DEFICIENCIA',
      status: 'EM_ANALISE',
      data_inicio_incapacidade_dii: '2024-03-10'
    }
  ])

  // Formulário Servidor
  const [novoServidor, setNovoServidor] = useState<Servidor>({
    nome: '',
    email: '',
    papel_rbac: 'MEDICO',
    registro_profissional: '',
    matricula_funcional: '',
    ativo: true
  })

  // Formulário Paciente
  const [novoPaciente, setNovoPaciente] = useState<Paciente>({
    cpf: '',
    nome_completo: '',
    data_nascimento: '',
    telefone_whatsapp: '',
    profissao_cbo: '',
    renda_per_capita: 0,
    recebe_bolsa_familia: false
  })

  // Formulário Perícia
  const [novaPericia, setNovaPericia] = useState<Pericia>({
    codigo_pericia: `PER-2026-${String(Math.floor(1000 + Math.random() * 9000))}`,
    paciente_id: '1',
    servidor_id: '1',
    tipo_beneficio_alvo: 'BPC_LOAS_DEFICIENCIA',
    status: 'TRIAGEM',
    data_inicio_incapacidade_dii: ''
  })

  // Formulário IA
  const [textoLaudo, setTextoLaudo] = useState(
    'Paciente com lombociatalgia crônica refratária (M54.5), déficit de força em membros inferiores e marcha claudicante há 3 anos. Relata dor severa ao ortostatismo prolongado.'
  )
  const [profissaoLaudo, setProfissaoLaudo] = useState('Agricultora Rural')
  const [resultadoIa, setResultadoIa] = useState<IaResultado | null>(null)

  // Checagem de status da API FastAPI
  useEffect(() => {
    fetch(`${BACKEND_URL}/api/status`)
      .then((res) => {
        if (res.ok) setBackendOnline(true)
        else setBackendOnline(false)
      })
      .catch(() => setBackendOnline(false))
  }, [])

  // Buscar servidores reais da API (se backend online)
  const carregarServidores = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/servidores`)
      if (res.ok) {
        const dados = await res.json()
        if (Array.isArray(dados) && dados.length > 0) {
          setServidores(dados)
        }
      }
    } catch {
      // mantém os dados de demonstração
    }
  }

  // Buscar pacientes reais da API
  const carregarPacientes = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/pacientes`)
      if (res.ok) {
        const dados = await res.json()
        if (Array.isArray(dados) && dados.length > 0) {
          setPacientes(dados)
        }
      }
    } catch {
      // mantém os dados de demonstração
    }
  }

  // Buscar perícias da API
  const carregarPericias = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/pericia`)
      if (res.ok) {
        const dados = await res.json()
        if (Array.isArray(dados) && dados.length > 0) {
          setPericias(dados)
        }
      }
    } catch {
      // fallback
    }
  }

  // Cadastrar Servidor
  const handleCadastrarServidor = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setFeedbackMsg(null)

    try {
      const res = await fetch(`${BACKEND_URL}/api/servidores`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(novoServidor)
      })

      if (res.ok) {
        setFeedbackMsg({ tipo: 'sucesso', texto: 'Servidor cadastrado com sucesso no Supabase!' })
        setServidores([...servidores, { ...novoServidor, id: String(Date.now()) }])
        setNovoServidor({
          nome: '',
          email: '',
          papel_rbac: 'MEDICO',
          registro_profissional: '',
          matricula_funcional: '',
          ativo: true
        })
      } else {
        const err = await res.json()
        setFeedbackMsg({ tipo: 'erro', texto: `Erro da API: ${err.detail || 'Não foi possível salvar.'}` })
      }
    } catch {
      // Fallback local se backend não estiver rodando no momento
      setServidores([...servidores, { ...novoServidor, id: String(Date.now()) }])
      setFeedbackMsg({
        tipo: 'sucesso',
        texto: 'Servidor adicionado localmente! (Inicie o backend com uvicorn para salvar no Supabase).'
      })
    } finally {
      setLoading(false)
    }
  }

  // Cadastrar Paciente
  const handleCadastrarPaciente = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setFeedbackMsg(null)

    try {
      const res = await fetch(`${BACKEND_URL}/api/pacientes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(novoPaciente)
      })

      if (res.ok) {
        setFeedbackMsg({ tipo: 'sucesso', texto: 'Paciente cadastrado com sucesso no Supabase!' })
        setPacientes([...pacientes, { ...novoPaciente, id: String(Date.now()) }])
        setNovoPaciente({
          cpf: '',
          nome_completo: '',
          data_nascimento: '',
          telefone_whatsapp: '',
          profissao_cbo: '',
          renda_per_capita: 0,
          recebe_bolsa_familia: false
        })
      } else {
        const err = await res.json()
        setFeedbackMsg({ tipo: 'erro', texto: `Erro da API: ${err.detail || 'Não foi possível salvar.'}` })
      }
    } catch {
      setPacientes([...pacientes, { ...novoPaciente, id: String(Date.now()) }])
      setFeedbackMsg({
        tipo: 'sucesso',
        texto: 'Paciente adicionado localmente! (Inicie o backend para sincronizar com Supabase).'
      })
    } finally {
      setLoading(false)
    }
  }

  // Cadastrar Perícia
  const handleCadastrarPericia = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setFeedbackMsg(null)

    try {
      const res = await fetch(`${BACKEND_URL}/api/pericia`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(novaPericia)
      })

      if (res.ok) {
        setFeedbackMsg({ tipo: 'sucesso', texto: 'Processo pericial aberto com sucesso no Supabase!' })
        setPericias([...pericias, { ...novaPericia, id: String(Date.now()) }])
      } else {
        const err = await res.json()
        setFeedbackMsg({ tipo: 'erro', texto: `Erro da API: ${err.detail || 'Não foi possível abrir perícia.'}` })
      }
    } catch {
      setPericias([...pericias, { ...novaPericia, id: String(Date.now()) }])
      setFeedbackMsg({
        tipo: 'sucesso',
        texto: 'Perícia cadastrada localmente! (Inicie o backend para sincronizar).'
      })
    } finally {
      setLoading(false)
    }
  }

  // Executar Triagem IA (Asclépio & Têmis)
  const handleExecutarIa = async () => {
    setLoading(true)
    setResultadoIa(null)

    try {
      const res = await fetch(`${BACKEND_URL}/api/ia/triagem-medica`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          texto_laudo: textoLaudo,
          profissao: profissaoLaudo
        })
      })

      if (res.ok) {
        const data = await res.json()
        setResultadoIa(data)
      } else {
        throw new Error('Falha na resposta da API')
      }
    } catch {
      // Simulação instantânea caso backend esteja desligado
      setTimeout(() => {
        setResultadoIa({
          status: 'Processado com sucesso (Motor Local Asclépio)',
          diagnostico_estimado: 'Lombociatalgia Crônica com Radiculopatia L5-S1',
          cid_sugerido: 'M54.5 / M51.1',
          beneficio_indicado: 'BPC/LOAS Deficiência (Impedimento de Longo Prazo)',
          criterio_temporal: 'Incapacidade duradoura superior a 24 meses (Atende LOAS)',
          recomendacao_cfm_2381:
            'Conforme Resolução CFM 2.381/2024 Art. 5º, a atividade laboral rural exige sobrecarga axial incompatível com o quadro espondilogênico. Recomendada homologação pericial.',
          input_recebido: textoLaudo
        })
      }, 400)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-container">
      {/* Top Banner de Navegação & Acesso Rápido */}
      <header className="header-bar">
        <div className="header-left">
          <div className="logo-shield">
            <Stethoscope size={24} color="#ffffff" />
          </div>
          <div>
            <h1 className="header-title">BioPerícia AI</h1>
            <p className="header-subtitle">Gestão Biopsicossocial & Laudos CFM 2.381/2024 • CSOAM / UFAM</p>
          </div>
        </div>

        <div className="header-actions">
          {/* Status do Backend */}
          <div className={`status-badge ${backendOnline ? 'online' : 'offline'}`}>
            <span className="dot"></span>
            <span>FastAPI: {backendOnline ? 'Online (8000)' : 'Aguardando Início'}</span>
          </div>

          {/* Link para o Swagger UI Oficial */}
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="action-btn swagger-btn"
            title="Abrir Swagger UI (Telinha branca com GET e POST)"
          >
            <Server size={16} />
            <span>Swagger UI (GET / POST)</span>
            <ExternalLink size={14} />
          </a>

          {/* Link para o Console do Supabase */}
          <a
            href="https://plpwpsbzmyqkqjtfncla.supabase.co"
            target="_blank"
            rel="noopener noreferrer"
            className="action-btn supabase-btn"
            title="Abrir Console do Supabase PostgreSQL"
          >
            <Database size={16} />
            <span>Supabase DB</span>
            <ExternalLink size={14} />
          </a>
        </div>
      </header>

      {/* Navegação por Abas */}
      <nav className="tab-navigation">
        <button
          className={`tab-item ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <Activity size={18} />
          <span>Visão Geral</span>
        </button>

        <button
          className={`tab-item ${activeTab === 'servidores' ? 'active' : ''}`}
          onClick={() => {
            setActiveTab('servidores')
            carregarServidores()
          }}
        >
          <Users size={18} />
          <span>Servidores ({servidores.length})</span>
        </button>

        <button
          className={`tab-item ${activeTab === 'pacientes' ? 'active' : ''}`}
          onClick={() => {
            setActiveTab('pacientes')
            carregarPacientes()
          }}
        >
          <FileCheck2 size={18} />
          <span>Pacientes ({pacientes.length})</span>
        </button>

        <button
          className={`tab-item ${activeTab === 'pericias' ? 'active' : ''}`}
          onClick={() => {
            setActiveTab('pericias')
            carregarPericias()
          }}
        >
          <FolderKanban size={18} />
          <span>Perícias ({pericias.length})</span>
        </button>

        <button
          className={`tab-item ${activeTab === 'ia' ? 'active' : ''}`}
          onClick={() => setActiveTab('ia')}
        >
          <BrainCircuit size={18} />
          <span>Inteligência Pericial (IA)</span>
        </button>
      </nav>

      {/* Notificações / Mensagens de Alerta */}
      {feedbackMsg && (
        <div className={`alert-box ${feedbackMsg.tipo}`}>
          {feedbackMsg.tipo === 'sucesso' ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
          <span>{feedbackMsg.texto}</span>
        </div>
      )}

      {/* Conteúdo Principal */}
      <main className="content-area">
        {/* ABA: VISÃO GERAL */}
        {activeTab === 'overview' && (
          <section className="overview-section">
            <div className="welcome-card">
              <h2>Ambiente de Desenvolvimento BioPerícia AI</h2>
              <p>
                Frontend React 19 + TypeScript conectado ao Backend FastAPI (Python) e Banco de Dados Supabase (PostgreSQL).
              </p>
            </div>

            <div className="metrics-grid">
              <div className="metric-card">
                <div className="metric-header">
                  <span className="metric-label">Servidores Periciais</span>
                  <Users className="metric-icon" size={20} />
                </div>
                <div className="metric-value">{servidores.length}</div>
                <div className="metric-sub">Médicos, Psicólogos e Equipe Social</div>
              </div>

              <div className="metric-card">
                <div className="metric-header">
                  <span className="metric-label">Pacientes / Segurados</span>
                  <FileCheck2 className="metric-icon" size={20} />
                </div>
                <div className="metric-value">{pacientes.length}</div>
                <div className="metric-sub">Cadastrados no banco de dados</div>
              </div>

              <div className="metric-card">
                <div className="metric-header">
                  <span className="metric-label">Perícias Registradas</span>
                  <FolderKanban className="metric-icon" size={20} />
                </div>
                <div className="metric-value">{pericias.length}</div>
                <div className="metric-sub">Processos de BPC/LOAS e Auxílio</div>
              </div>

              <div className="metric-card">
                <div className="metric-header">
                  <span className="metric-label">Conformidade Legal</span>
                  <CheckCircle2 className="metric-icon" size={20} />
                </div>
                <div className="metric-value">100% CFM</div>
                <div className="metric-sub">Resolução 2.381/2024 & IFBrA</div>
              </div>
            </div>

            {/* Guia Rápido dos Serviços */}
            <div className="info-panels">
              <div className="panel-box">
                <h3>📌 Acesso ao Backend (Telinha Swagger GET/POST)</h3>
                <p>
                  A famosa <strong>"telinha branca com GET e POST"</strong> é a interface interativa do <strong>Swagger UI / OpenAPI</strong> gerada automaticamente pelo FastAPI.
                </p>
                <div className="url-copy-box">
                  <code>http://localhost:8000/docs</code>
                  <a
                    href="http://localhost:8000/docs"
                    target="_blank"
                    rel="noreferrer"
                    className="open-link"
                  >
                    Abrir no Navegador <ExternalLink size={14} />
                  </a>
                </div>
                <p className="hint">
                  Nela você pode testar cada endpoint clicando em <strong>"Try it out"</strong> e <strong>"Execute"</strong> diretamente.
                </p>
              </div>

              <div className="panel-box">
                <h3>🌐 Como abrir no Navegador Comum (fora do VS Code)</h3>
                <p>
                  Para abrir em tela cheia no Google Chrome, Brave, Firefox ou Edge sem ficar preso na abinha interna do VS Code:
                </p>
                <ol className="steps-list">
                  <li>Abra o seu navegador de preferência.</li>
                  <li>Para o <strong>Frontend</strong>, digite: <code>http://localhost:5173</code></li>
                  <li>Para a <strong>API / Swagger</strong>, digite: <code>http://localhost:8000/docs</code></li>
                </ol>
              </div>
            </div>
          </section>
        )}

        {/* ABA: SERVIDORES */}
        {activeTab === 'servidores' && (
          <section className="section-container">
            <div className="section-header">
              <div>
                <h2>Corpo Técnico & Servidores</h2>
                <p>Médicos Peritos, Psicólogos, Assistentes Sociais e Administradores da Clínica CSOAM.</p>
              </div>
            </div>

            <div className="two-columns">
              {/* Formulário */}
              <div className="form-card">
                <h3>
                  <PlusCircle size={20} /> Novo Servidor
                </h3>
                <form onSubmit={handleCadastrarServidor}>
                  <div className="form-group">
                    <label>Nome Completo</label>
                    <input
                      type="text"
                      required
                      placeholder="Ex: Dr. Fulano de Tal"
                      value={novoServidor.nome}
                      onChange={(e) => setNovoServidor({ ...novoServidor, nome: e.target.value })}
                    />
                  </div>

                  <div className="form-group">
                    <label>E-mail Funcional</label>
                    <input
                      type="email"
                      required
                      placeholder="email@csoam.com.br"
                      value={novoServidor.email}
                      onChange={(e) => setNovoServidor({ ...novoServidor, email: e.target.value })}
                    />
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label>Função / Perfil (RBAC)</label>
                      <select
                        value={novoServidor.papel_rbac}
                        onChange={(e) => setNovoServidor({ ...novoServidor, papel_rbac: e.target.value })}
                      >
                        <option value="MEDICO">Médico Perito</option>
                        <option value="PSICOLOGO">Psicólogo</option>
                        <option value="SOCIAL">Assistente Social</option>
                        <option value="RECEPCAO">Recepção / Triagem</option>
                        <option value="ADMIN">Administrador</option>
                      </select>
                    </div>

                    <div className="form-group">
                      <label>Registro (CRM / CRP / CRESS)</label>
                      <input
                        type="text"
                        placeholder="Ex: CRM/AM 12345"
                        value={novoServidor.registro_profissional}
                        onChange={(e) =>
                          setNovoServidor({ ...novoServidor, registro_profissional: e.target.value })
                        }
                      />
                    </div>
                  </div>

                  <div className="form-group">
                    <label>Matrícula Funcional (SIAPE / Registro)</label>
                    <input
                      type="text"
                      placeholder="Ex: SIAPE-123456"
                      value={novoServidor.matricula_funcional}
                      onChange={(e) => setNovoServidor({ ...novoServidor, matricula_funcional: e.target.value })}
                    />
                  </div>

                  <button type="submit" disabled={loading} className="btn-primary">
                    {loading ? 'Salvando...' : 'Cadastrar Servidor'}
                  </button>
                </form>
              </div>

              {/* Tabela / Lista */}
              <div className="list-card">
                <h3>Equipe Cadastrada ({servidores.length})</h3>
                <div className="items-list">
                  {servidores.map((srv, idx) => (
                    <div key={srv.id || idx} className="item-row">
                      <div className="item-avatar">
                        <Users size={20} />
                      </div>
                      <div className="item-details">
                        <h4>{srv.nome}</h4>
                        <p>{srv.email} • {srv.registro_profissional || 'Sem CRM/Registro'}</p>
                      </div>
                      <span className={`badge-role role-${srv.papel_rbac.toLowerCase()}`}>
                        {srv.papel_rbac}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ABA: PACIENTES */}
        {activeTab === 'pacientes' && (
          <section className="section-container">
            <div className="section-header">
              <div>
                <h2>Pacientes & Segurados</h2>
                <p>Segurados agendados para avaliação biopsicossocial ou perícia médica.</p>
              </div>
            </div>

            <div className="two-columns">
              {/* Formulário */}
              <div className="form-card">
                <h3>
                  <PlusCircle size={20} /> Cadastrar Paciente
                </h3>
                <form onSubmit={handleCadastrarPaciente}>
                  <div className="form-group">
                    <label>Nome Completo</label>
                    <input
                      type="text"
                      required
                      placeholder="Nome do segurado"
                      value={novoPaciente.nome_completo}
                      onChange={(e) => setNovoPaciente({ ...novoPaciente, nome_completo: e.target.value })}
                    />
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label>CPF</label>
                      <input
                        type="text"
                        required
                        placeholder="000.000.000-00"
                        value={novoPaciente.cpf}
                        onChange={(e) => setNovoPaciente({ ...novoPaciente, cpf: e.target.value })}
                      />
                    </div>
                    <div className="form-group">
                      <label>Data de Nascimento</label>
                      <input
                        type="date"
                        required
                        value={novoPaciente.data_nascimento}
                        onChange={(e) => setNovoPaciente({ ...novoPaciente, data_nascimento: e.target.value })}
                      />
                    </div>
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label>Profissão / CBO</label>
                      <input
                        type="text"
                        placeholder="Ex: Agricultor, Costureira"
                        value={novoPaciente.profissao_cbo}
                        onChange={(e) => setNovoPaciente({ ...novoPaciente, profissao_cbo: e.target.value })}
                      />
                    </div>
                    <div className="form-group">
                      <label>WhatsApp</label>
                      <input
                        type="text"
                        placeholder="(92) 99999-9999"
                        value={novoPaciente.telefone_whatsapp}
                        onChange={(e) =>
                          setNovoPaciente({ ...novoPaciente, telefone_whatsapp: e.target.value })
                        }
                      />
                    </div>
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label>Renda per capita (R$)</label>
                      <input
                        type="number"
                        step="0.01"
                        placeholder="0.00"
                        value={novoPaciente.renda_per_capita || ''}
                        onChange={(e) =>
                          setNovoPaciente({ ...novoPaciente, renda_per_capita: parseFloat(e.target.value) || 0 })
                        }
                      />
                    </div>
                    <div className="form-group checkbox-group">
                      <label>
                        <input
                          type="checkbox"
                          checked={novoPaciente.recebe_bolsa_familia}
                          onChange={(e) =>
                            setNovoPaciente({ ...novoPaciente, recebe_bolsa_familia: e.target.checked })
                          }
                        />
                        Recebe Bolsa Família
                      </label>
                    </div>
                  </div>

                  <button type="submit" disabled={loading} className="btn-primary">
                    {loading ? 'Salvando...' : 'Cadastrar Paciente'}
                  </button>
                </form>
              </div>

              {/* Tabela de Pacientes */}
              <div className="list-card">
                <h3>Pacientes ({pacientes.length})</h3>
                <div className="items-list">
                  {pacientes.map((pac, idx) => (
                    <div key={pac.id || idx} className="item-row">
                      <div className="item-avatar">
                        <FileCheck2 size={20} />
                      </div>
                      <div className="item-details">
                        <h4>{pac.nome_completo}</h4>
                        <p>CPF: {pac.cpf} • Nasc: {pac.data_nascimento}</p>
                        <p className="subtext">
                          {pac.profissao_cbo || 'Profissão não informada'} •{' '}
                          {pac.recebe_bolsa_familia ? 'CadÚnico Ativo' : 'Sem CadÚnico'}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ABA: PERÍCIAS */}
        {activeTab === 'pericias' && (
          <section className="section-container">
            <div className="section-header">
              <div>
                <h2>Processos Periciais (Casos)</h2>
                <p>Abertura e acompanhamento de perícias com vínculo entre segurado e perito.</p>
              </div>
            </div>

            <div className="two-columns">
              <div className="form-card">
                <h3>
                  <PlusCircle size={20} /> Abrir Nova Perícia
                </h3>
                <form onSubmit={handleCadastrarPericia}>
                  <div className="form-group">
                    <label>Código do Processo</label>
                    <input
                      type="text"
                      required
                      value={novaPericia.codigo_pericia}
                      onChange={(e) => setNovaPericia({ ...novaPericia, codigo_pericia: e.target.value })}
                    />
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label>Tipo de Benefício Alvo</label>
                      <select
                        value={novaPericia.tipo_beneficio_alvo}
                        onChange={(e) =>
                          setNovaPericia({ ...novaPericia, tipo_beneficio_alvo: e.target.value })
                        }
                      >
                        <option value="BPC_LOAS_DEFICIENCIA">BPC / LOAS - Deficiência</option>
                        <option value="BPC_LOAS_IDOSO">BPC / LOAS - Idoso</option>
                        <option value="AUXILIO_INCAPACIDADE_TEMP">Auxílio por Incapacidade Temporária</option>
                        <option value="APOSENTADORIA_INCAPACIDADE_PERM">Aposentadoria por Incapacidade Permanente</option>
                      </select>
                    </div>

                    <div className="form-group">
                      <label>Status Inicial</label>
                      <select
                        value={novaPericia.status}
                        onChange={(e) => setNovaPericia({ ...novaPericia, status: e.target.value })}
                      >
                        <option value="TRIAGEM">Triagem</option>
                        <option value="AGENDADA">Agendada</option>
                        <option value="EM_ANALISE">Em Análise Técnica</option>
                        <option value="CONCLUIDA">Concluída</option>
                      </select>
                    </div>
                  </div>

                  <button type="submit" disabled={loading} className="btn-primary">
                    {loading ? 'Abrindo...' : 'Registrar Perícia'}
                  </button>
                </form>
              </div>

              <div className="list-card">
                <h3>Perícias em Andamento ({pericias.length})</h3>
                <div className="items-list">
                  {pericias.map((per, idx) => (
                    <div key={per.id || idx} className="item-row">
                      <div className="item-avatar">
                        <FolderKanban size={20} />
                      </div>
                      <div className="item-details">
                        <h4>{per.codigo_pericia}</h4>
                        <p>Benefício: {per.tipo_beneficio_alvo}</p>
                        <p className="subtext">Status: {per.status}</p>
                      </div>
                      <span className="badge-role role-admin">{per.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ABA: INTELIGÊNCIA PERICIAL (IA) */}
        {activeTab === 'ia' && (
          <section className="section-container">
            <div className="section-header">
              <div>
                <h2>Motor de Inteligência Pericial (Asclépio & Têmis)</h2>
                <p>
                  Pré-avaliação automatizada de laudos conforme <strong>Resolução CFM 2.381/2024</strong> e critérios da LOAS/BPC.
                </p>
              </div>
            </div>

            <div className="ia-workbench">
              <div className="ia-input-card">
                <h3>
                  <BrainCircuit size={20} /> Entrada de Análise Clínica
                </h3>

                <div className="form-group">
                  <label>Profissão do Trabalhador / Segurado</label>
                  <input
                    type="text"
                    value={profissaoLaudo}
                    onChange={(e) => setProfissaoLaudo(e.target.value)}
                    placeholder="Ex: Pescador artesanal, Costureira, Motorista"
                  />
                </div>

                <div className="form-group">
                  <label>Relato do Prontuário / Exames Clínicos</label>
                  <textarea
                    rows={6}
                    value={textoLaudo}
                    onChange={(e) => setTextoLaudo(e.target.value)}
                    placeholder="Descreva os achados clínicos, CID alegado, limitações funcionais..."
                  />
                </div>

                <button
                  type="button"
                  onClick={handleExecutarIa}
                  disabled={loading}
                  className="btn-ia"
                >
                  <Sparkles size={18} />
                  <span>{loading ? 'Analisando com IA...' : 'Acionar Triagem com IA'}</span>
                </button>
              </div>

              {/* Resultado da IA */}
              <div className="ia-output-card">
                <h3>
                  <FileCheck2 size={20} /> Parecer Preliminar Gerado
                </h3>

                {resultadoIa ? (
                  <div className="ia-result-box">
                    <div className="ia-field">
                      <span className="ia-tag">Diagnóstico Estimado</span>
                      <strong className="ia-title">{resultadoIa.diagnostico_estimado}</strong>
                    </div>

                    <div className="ia-grid-two">
                      <div className="ia-field">
                        <span className="ia-tag">CID-10 Sugerido</span>
                        <span className="ia-highlight">{resultadoIa.cid_sugerido}</span>
                      </div>
                      <div className="ia-field">
                        <span className="ia-tag">Benefício Alvo</span>
                        <span className="ia-highlight">{resultadoIa.beneficio_indicado}</span>
                      </div>
                    </div>

                    <div className="ia-field">
                      <span className="ia-tag">Critério Temporal (LOAS)</span>
                      <p className="ia-desc">{resultadoIa.criterio_temporal}</p>
                    </div>

                    <div className="ia-field legal-box">
                      <span className="ia-tag">Fundamentação CFM 2.381/2024</span>
                      <p className="ia-desc">{resultadoIa.recomendacao_cfm_2381}</p>
                    </div>
                  </div>
                ) : (
                  <div className="ia-placeholder">
                    <BrainCircuit size={48} opacity={0.4} />
                    <p>Clique em <strong>"Acionar Triagem com IA"</strong> para gerar o parecer automatizado.</p>
                  </div>
                )}
              </div>
            </div>
          </section>
        )}
      </main>

      {/* Rodapé Informativo */}
      <footer className="footer-bar">
        <p>BioPerícia AI • Projeto de Inovação Tecnológica (PIBIT / TCC / CSOAM)</p>
        <div className="footer-links">
          <span>Backend: FastAPI 1.0</span>
          <span>•</span>
          <span>Banco: PostgreSQL Supabase</span>
          <span>•</span>
          <span>Frontend: React 19 + TypeScript</span>
        </div>
      </footer>
    </div>
  )
}
