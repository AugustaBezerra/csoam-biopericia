import { useEffect, useState } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import {
  observarDocumentos,
  observarPacientes,
  observarPericias,
  type Pericia,
} from '../../services/firestore';
import './Home.css';

export type PageId = 'home' | 'pacientes' | 'triagem' | 'pericias' | 'atestado' | 'menu';

interface HomeProps {
  onNavigate: (page: PageId, periciaId?: string) => void;
}

export function Home({ onNavigate }: HomeProps) {
  const { user, userProfile, role } = useAuth();
  const displayName = userProfile?.nome || (user?.email ? user.email.split('@')[0] : 'Usuário');

  const [totalPacientes, setTotalPacientes] = useState<number | null>(null);
  const [periciasAbertas, setPericiasAbertas] = useState<Pericia[]>([]);
  const [docsIlegiveis, setDocsIlegiveis] = useState<number | null>(null);
  const [erro, setErro] = useState('');

  useEffect(() => {
    const unsubPac = observarPacientes(
      (list) => setTotalPacientes(list.length),
      (err) => setErro(err.message)
    );
    const unsubPer = observarPericias(
      (list) => setPericiasAbertas(list.filter((p) => p.status !== 'Concluída')),
      (err) => setErro(err.message)
    );
    const unsubDoc = observarDocumentos(
      undefined,
      (list) => setDocsIlegiveis(list.filter((d) => d.legibilidade === 'ilegivel').length),
      (err) => setErro(err.message)
    );
    return () => {
      unsubPac();
      unsubPer();
      unsubDoc();
    };
  }, []);

  return (
    <div className="home-page">
      <div className="banner">
        <h2>Olá, {displayName}</h2>
        <p>{role} · CSOAM</p>
      </div>

      {erro && (
        <div className="card" style={{ borderLeft: '4px solid var(--red)' }}>
          <small style={{ color: 'var(--red)' }}>Erro ao sincronizar Firestore: {erro}</small>
        </div>
      )}

      <div className="kpis">
        <div className="card kpi">
          <span>Pacientes</span>
          <b>{totalPacientes === null ? '—' : totalPacientes}</b>
        </div>
        <div className="card kpi">
          <span>Perícias abertas</span>
          <b>{periciasAbertas.length}</b>
        </div>
        <div className="card kpi">
          <span>Documentos ilegíveis</span>
          <b>{docsIlegiveis === null ? '—' : docsIlegiveis}</b>
        </div>
      </div>

      <h3 className="section-title">Começar</h3>
      <div className="home-actions">
        <button type="button" className="card home-action-btn" onClick={() => onNavigate('pacientes')}>
          1. Cadastrar paciente (ou subir lote)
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
          <small>Nenhuma perícia em aberto no momento. Cadastre um paciente para iniciar.</small>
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
