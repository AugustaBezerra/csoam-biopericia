import { useState } from 'react';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { Layout } from './components/Layout/Layout';
import { Login } from './pages/Login/Login';
import { Home, type PageId } from './pages/Home/Home';
import { Pacientes } from './pages/Pacientes/Pacientes';
import { Triagem } from './pages/Triagem/Triagem';
import { Pericias } from './pages/Pericias/Pericias';
import { Menu } from './pages/Menu/Menu';

function AppContent() {
  const { user, loading } = useAuth();
  const [demoMode, setDemoMode] = useState(false);
  const [activePage, setActivePage] = useState<PageId>('home');
  const [selectedPericiaId, setSelectedPericiaId] = useState<string | undefined>(undefined);

  const handleNavigate = (page: PageId, periciaId?: string) => {
    if (periciaId) setSelectedPericiaId(periciaId);
    setActivePage(page);
  };

  if (loading) {
    return (
      <div style={{ padding: 32, textAlign: 'center', color: 'var(--muted)' }}>
        Carregando...
      </div>
    );
  }

  if (!user && !demoMode) {
    return <Login onDemoEnter={() => setDemoMode(true)} />;
  }

  return (
    <Layout activePage={activePage} onNavigate={handleNavigate}>
      {activePage === 'home' && <Home onNavigate={handleNavigate} />}
      {activePage === 'pacientes' && <Pacientes />}
      {activePage === 'triagem' && <Triagem />}
      {activePage === 'pericias' && <Pericias selectedPericiaId={selectedPericiaId} />}
      {activePage === 'menu' && <Menu onExitDemo={() => setDemoMode(false)} />}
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
