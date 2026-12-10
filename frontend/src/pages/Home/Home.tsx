import { useAuth } from '../../contexts/AuthContext';
import './Home.css';

export type PageId = 'home' | 'pacientes' | 'triagem' | 'pericias' | 'menu';

interface HomeProps {
  onNavigate: (page: PageId) => void;
}

export function Home({ onNavigate }: HomeProps) {
  const { user, role } = useAuth();
  const displayName = user?.email ? user.email.split('@')[0] : 'Domy';

  return (
    <div className="home-page">
      <div className="banner">
        <h2>Olá, {displayName}</h2>
        <p>{role} · CSOAM</p>
      </div>

      <div className="kpis">
        <div className="card kpi">
          <span>Pacientes</span>
          <b>1</b>
        </div>
        <div className="card kpi">
          <span>Perícias abertas</span>
          <b>1</b>
        </div>
        <div className="card kpi">
          <span>Documentos ilegíveis</span>
          <b>1</b>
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
      <div className="card home-case-card" onClick={() => onNavigate('pericias')}>
        <div className="home-case-avatar">ME</div>
        <div className="home-case-info">
          <strong>Maria Exemplo (fictícia)</strong>
          <small>PER-2026-001 · BPC-E87</small>
          <small>Em preparação · IFBrA incompleto</small>
        </div>
        <span className="pill amber">Em aberto</span>
      </div>
    </div>
  );
}
