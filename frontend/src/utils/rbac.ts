import type { UserRole } from '../contexts/AuthContext';

export const ALL_AGENT_TABS = [
  'Hermes · Documentos',
  'Asclépio',
  'Têmis',
  'Psique',
  'Héstia',
  'IFBrA',
  'Íris',
  'Relatórios',
] as const;

export type AgentTab = (typeof ALL_AGENT_TABS)[number];

const ROLE_TABS: Record<UserRole, AgentTab[]> = {
  Desenvolvedor: [...ALL_AGENT_TABS],
  'Médico Perito': [...ALL_AGENT_TABS],
  'Serviço Social': ['Hermes · Documentos', 'Héstia', 'IFBrA', 'Íris', 'Relatórios'],
  Psicólogo: ['Hermes · Documentos', 'Psique', 'IFBrA', 'Relatórios'],
  'Recepção / Secretaria': ['Hermes · Documentos', 'Íris'],
  Gestor: [...ALL_AGENT_TABS],
};

export function getAllowedTabs(role: UserRole): AgentTab[] {
  return ROLE_TABS[role] ?? [...ALL_AGENT_TABS];
}

export function canEditParecer(role: UserRole, tab: AgentTab): boolean {
  if (role === 'Gestor') return false;
  if (role === 'Recepção / Secretaria') return tab === 'Hermes · Documentos' || tab === 'Íris';
  return true;
}
