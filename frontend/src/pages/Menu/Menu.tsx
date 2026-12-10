import { useAuth, type UserRole } from '../../contexts/AuthContext';
import './Menu.css';

const ROLES: UserRole[] = [
  'Médico Perito',
  'Psicólogo',
  'Assistente Social',
  'Recepção / Secretaria',
  'Gestor',
  'Desenvolvedora',
];

interface MenuProps {
  onExitDemo?: () => void;
}

export function Menu({ onExitDemo }: MenuProps) {
  const { user, role, setRole, logout } = useAuth();

  const handleLogout = async () => {
    if (user) {
      await logout();
    } else if (onExitDemo) {
      onExitDemo();
    }
  };

  return (
    <div className="menu-page">
      <div className="banner">
        <h2>Menu & Perfil</h2>
        <p>{user?.email ?? 'Modo demonstração'}</p>
      </div>

      <h3 className="section-title">Perfil de acesso (RBAC)</h3>
      <div className="card">
        <label>
          Ver sistema como
          <select value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>
      </div>

      <button type="button" className="btn outline menu-logout-btn" onClick={handleLogout}>
        Sair da conta
      </button>
    </div>
  );
}
