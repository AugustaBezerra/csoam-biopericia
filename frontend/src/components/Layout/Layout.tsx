import React, { useState } from 'react';
import { Home, Users, Folder, ClipboardList, FileCheck2, Menu as MenuIcon, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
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
  { id: 'atestado', label: 'Atestado CIN', Icon: FileCheck2 },
  { id: 'menu', label: 'Menu', Icon: MenuIcon },
];

export function Layout({ activePage, onNavigate, children }: LayoutProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className={`app-shell ${collapsed ? 'is-collapsed' : ''}`}>
      <header className="topbar">
        <img src="./logo-csoa.png" alt="CSOAM" />
        <strong>BioPerícia AI</strong>
      </header>

      <nav className="tabbar" aria-label="Navegação principal">
        <div className="brand">
          {!collapsed && <img src="./logo-csoa.png" alt="CSOAM" />}
          <div className="brand-row">
            {!collapsed && <span>BioPerícia AI</span>}
            <button
              type="button"
              className="collapse-btn"
              title={collapsed ? 'Expandir menu' : 'Recolher menu'}
              onClick={() => setCollapsed(!collapsed)}
            >
              {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            </button>
          </div>
        </div>

        {NAV_ITEMS.map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            title={label}
            className={`tab ${activePage === id ? 'is-active' : ''}`}
            onClick={() => onNavigate(id)}
          >
            <Icon className="ti" size={20} />
            <span className="tab-label">{label}</span>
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
