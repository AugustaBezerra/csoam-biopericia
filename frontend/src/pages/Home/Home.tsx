import { useEffect, useState } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import {
  listarDocumentos,
  listarPacientes,
  listarPericias,
  type Pericia,
} from '../../services/firestore';
import './Home.css';

export type PageId = 'home' | 'pacientes' | 'triagem' | 'pericias' | 'menu';

interface HomeProps {
  onNavigate: (page: PageId, periciaId?: string) => void;
}

export function Home({ onNavigate }: HomeProps) {
  const { user, role } = useAuth();
  const displayName = user?.email ? user.email.split('@')[0] : 'Domy';

  const [totalPacientes, setTotalPacientes] = useState(0);
  const [periciasAbertas, setPericiasAbertas] = useState<Pericia[]>([]);
  const [docsIlegiveis, setDocsIlegiveis] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [pacs, pericias, docs] = await Promise.all([
          listarPacientes(),
          listarPericias(),
          listarDocumentos(),
        ]);
        if (!active) return;
        setTotalPacientes(pacs.length);
        setPericiasAbertas(pericias.filter((p) => p.status !== 'Concluída'));
        setDocsIlegiveis(docs.filter((d) => d.legibilidade === 'ilegivel').length);
      } catch {
        // Mantém estado vazio caso Firestore ainda não tenha dados/permissão
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="home-page">
      <div className="banner">
        <h2>Olá, {displayName}</h2>
        <p>{role} · CSOAM</p>
      </div>

      <div className="kpis">
        <div className="card kpi">
          <span>Pacientes</span>
          <b>{loading ? '—' : totalPacientes}</b>
        </div>
        <div className="card kpi">
          <span>Perícias abertas</span>
          <b>{loading ? '—' : periciasAbertas.length}</b>
        </div>
        <div className="card kpi">
          <span>Documentos ilegíveis</span>
          <b>{loading ? '—' : docsIlegiveis}</b>
        </div>
      </div>

      <h3 className="section-title">Começar</h3>
      <div className="home-actions">
        <button type="button" className="card home-action-btn" onClick={() => onNavigate('pacientes')}>
          1. Cadastrar paciente
        </button>
        <button type="button" className="card home-action-btn" onClick={() => onNavigate('triagem')}>
          2. Fazer a triagem
        </button>
        <button type="button" className="card home-action-btn" onClick={() => onNavigate('pericias')}>
          3. Pareceres e relatórios
        </button>
      </div>

      <h3 className="section-title">Perícias em aberto</h3>
      {periciasAbertas.length === 0 ? (
        <div className="card">
          <small>
            {loading
              ? 'Carregando perícias...'
              : 'Nenhuma perícia em aberto no Firestore. Cadastre um paciente para iniciar.'}
          </small>
        </div>
      ) : (
        periciasAbertas.map((p) => (
          <div
            key={p.id}
            className="card home-case-card"
            onClick={() => onNavigate('pericias', p.id)}
          >
            <div className="home-case-avatar">{p.pacienteNome.slice(0, 2).toUpperCase()}</div>
            <div className="home-case-info">
              <strong>{p.pacienteNome}</strong>
              <small>
                {p.codigo} · {p.beneficio}
              </small>
              <small>
                Pasta {p.pasta} · {p.ifbraStatus}
              </small>
            </div>
            <span className="pill amber">{p.status}</span>
          </div>
        ))
      )}
    </div>
  );
}
