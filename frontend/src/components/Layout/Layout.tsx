import React from 'react';
import { Home, Users, Folder, ClipboardList, Menu as MenuIcon } from 'lucide-react';
import type { PageId } from '../../pages/Home/Home';
import './Layout.css';

interface LayoutProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  children: React.ReactNode;
}

const NAV_ITEMS: { id: PageId; label: string; Icon: typeof Home }[] = [
  { id: 'home', label: 'Início', Icon: Home },
  { id: 'pacientes', label: 'Pacientes', Icon: Users },
  { id: 'triagem', label: 'Triagem', Icon: Folder },
  { id: 'pericias', label: 'Perícias', Icon: ClipboardList },
  { id: 'menu', label: 'Menu', Icon: MenuIcon },
];

export function Layout({ activePage, onNavigate, children }: LayoutProps) {
  return (
    <div className="app-shell">
      <header className="topbar">
        <img src="./logo-csoa.png" alt="CSOAM" />
        <strong>BioPerícia AI</strong>
      </header>

      <nav className="tabbar" aria-label="Navegação principal">
        <div className="brand">
          <img src="./logo-csoa.png" alt="CSOAM" />
          <span>BioPerícia AI</span>
        </div>

        {NAV_ITEMS.map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            className={`tab ${activePage === id ? 'is-active' : ''}`}
            onClick={() => onNavigate(id)}
          >
            <Icon className="ti" size={20} />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="app-content">
        <p className="demo-banner">Demonstração. Não insira dados reais de pacientes.</p>
        <main className="main-container">{children}</main>
      </div>
    </div>
  );
}
