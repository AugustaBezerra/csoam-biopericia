import { useEffect, useState } from 'react';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { Layout } from './components/Layout/Layout';
import { Login } from './pages/Login/Login';
import { Home, type PageId } from './pages/Home/Home';
import { Pacientes } from './pages/Pacientes/Pacientes';
import { Triagem } from './pages/Triagem/Triagem';
import { Pericias } from './pages/Pericias/Pericias';
import { AtestadoCIN } from './pages/AtestadoCIN/AtestadoCIN';
import { Menu } from './pages/Menu/Menu';

const VALID_PAGES: PageId[] = ['home', 'pacientes', 'triagem', 'pericias', 'atestado', 'menu'];

function parseHash(): { page: PageId; periciaId?: string } {
  const raw = window.location.hash.replace(/^#\/?/, '');
  if (!raw) return { page: 'home' };
  const [pagePart, periciaPart] = raw.split('/');
  const page = VALID_PAGES.includes(pagePart as PageId) ? (pagePart as PageId) : 'home';
  return {
    page,
    periciaId: periciaPart ? decodeURIComponent(periciaPart) : undefined,
  };
}

function AppContent() {
  const { user, userProfile, loading, logout } = useAuth();
  const initial = parseHash();
  const [activePage, setActivePage] = useState<PageId>(initial.page);
  const [selectedPericiaId, setSelectedPericiaId] = useState<string | undefined>(initial.periciaId);

  useEffect(() => {
    const onHashChange = () => {
      const next = parseHash();
      setActivePage(next.page);
      if (next.periciaId !== undefined) setSelectedPericiaId(next.periciaId);
    };
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const handleNavigate = (page: PageId, periciaId?: string) => {
    const nextPericiaId = periciaId ?? (page === 'pericias' ? selectedPericiaId : undefined);
    if (periciaId) setSelectedPericiaId(periciaId);
    setActivePage(page);
    window.location.hash =
      page === 'pericias' && nextPericiaId
        ? `#/pericias/${encodeURIComponent(nextPericiaId)}`
        : `#/${page}`;
  };

  if (loading) {
    return (
      <div style={{ padding: 32, textAlign: 'center', color: 'var(--muted)' }}>
        Carregando...
      </div>
    );
  }

  if (!user) {
    return <Login />;
  }

  if (user && userProfile && userProfile.status !== 'aprovado') {
    return (
      <div className="login-wrapper">
        <div className="card login-card">
          <img src="./logo-csoa.png" alt="CSOAM" className="login-logo" />
          <h2 className="login-title">
            {userProfile.status === 'bloqueado'
              ? 'Acesso bloqueado'
              : 'Aguardando liberação'}
          </h2>
          <p style={{ fontSize: 14, color: 'var(--muted)' }}>
            Conta: <strong>{userProfile.email}</strong>
          </p>
          <p style={{ fontSize: 13, color: 'var(--muted)' }}>
            {userProfile.status === 'bloqueado'
              ? 'Seu acesso foi bloqueado pela equipe de desenvolvimento.'
              : 'Seu cadastro foi recebido. Um Desenvolvedor (Augusta ou Domy) precisa liberar o seu perfil.'}
          </p>
          <button type="button" className="btn outline" onClick={logout}>
            Sair
          </button>
        </div>
      </div>
    );
  }

  return (
    <Layout activePage={activePage} onNavigate={handleNavigate}>
      {activePage === 'home' && <Home onNavigate={handleNavigate} />}
      {activePage === 'pacientes' && <Pacientes />}
      {activePage === 'triagem' && <Triagem onNavigate={handleNavigate} />}
      {activePage === 'pericias' && <Pericias selectedPericiaId={selectedPericiaId} />}
      {activePage === 'atestado' && <AtestadoCIN />}
      {activePage === 'menu' && <Menu />}
    </Layout>
  );
}

export function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

export default App;
