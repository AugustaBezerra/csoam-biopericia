import { useEffect, useState } from 'react';
import {
  addDoc,
  collection,
  doc,
  limit,
  onSnapshot,
  orderBy,
  query,
  serverTimestamp,
  updateDoc,
} from 'firebase/firestore';
import { useAuth, type UserProfile, type UserRole } from '../../contexts/AuthContext';
import { db } from '../../services/firebase';
import './Menu.css';

const ROLES: UserRole[] = [
  'Desenvolvedor',
  'Médico Perito',
  'Serviço Social',
  'Psicólogo',
  'Recepção / Secretaria',
  'Gestor',
];

interface AuditEntry {
  id: string;
  autorEmail: string;
  acao: string;
  alvoEmail: string;
  detalhe?: string;
}

interface MenuProps {
  onExitDemo?: () => void;
}

export function Menu({ onExitDemo }: MenuProps) {
  const { user, userProfile, role, setRole, logout } = useAuth();
  const isDev = userProfile?.perfil === 'Desenvolvedor';

  const [usuarios, setUsuarios] = useState<UserProfile[]>([]);
  const [auditoria, setAuditoria] = useState<AuditEntry[]>([]);
  const [perfisSelecionados, setPerfisSelecionados] = useState<Record<string, UserRole>>({});

  useEffect(() => {
    if (!isDev) return;
    const unsubUsers = onSnapshot(collection(db, 'usuarios'), (snap) => {
      const list = snap.docs.map((d) => d.data() as UserProfile);
      setUsuarios(list);
    });
    const unsubAudit = onSnapshot(
      query(collection(db, 'auditoria'), orderBy('criadoEm', 'desc'), limit(15)),
      (snap) => {
        setAuditoria(
          snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<AuditEntry, 'id'>) }))
        );
      }
    );
    return () => {
      unsubUsers();
      unsubAudit();
    };
  }, [isDev]);

  const handleAprovar = async (alvo: UserProfile, novoStatus: 'aprovado' | 'bloqueado') => {
    const novoPerfil = perfisSelecionados[alvo.uid] ?? alvo.perfil ?? 'Serviço Social';
    const autorEmail = user?.email ?? 'desenvolvedor';
    await updateDoc(doc(db, 'usuarios', alvo.uid), {
      status: novoStatus,
      perfil: novoPerfil,
      aprovadoPor: autorEmail,
      aprovadoEm: serverTimestamp(),
    });
    await addDoc(collection(db, 'auditoria'), {
      autorEmail,
      acao: novoStatus === 'aprovado' ? 'Aprovou usuário' : 'Bloqueou usuário',
      alvoEmail: alvo.email,
      detalhe: `Perfil: ${novoPerfil}`,
      criadoEm: serverTimestamp(),
    });
  };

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
        <p>
          {userProfile ? `${userProfile.nome} (${userProfile.perfil})` : user?.email ?? 'Modo demonstração'}
        </p>
      </div>

      {isDev && (
        <>
          <h3 className="section-title">Solicitações & Usuários ({usuarios.length})</h3>
          {usuarios.map((u) => (
            <div key={u.uid} className="card" style={{ display: 'grid', gap: 8 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <strong>{u.nome}</strong>
                  <small>{u.email}</small>
                  {u.aprovadoPor && <small>Liberado por: {u.aprovadoPor}</small>}
                </div>
                <span
                  className={`pill ${
                    u.status === 'aprovado' ? 'lime' : u.status === 'bloqueado' ? 'red' : 'amber'
                  }`}
                >
                  {u.status}
                </span>
              </div>

              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <select
                  value={perfisSelecionados[u.uid] ?? u.perfil}
                  onChange={(e) =>
                    setPerfisSelecionados((prev) => ({
                      ...prev,
                      [u.uid]: e.target.value as UserRole,
                    }))
                  }
                  style={{ flex: 1, minWidth: 160 }}
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn primary"
                  style={{ width: 'auto', marginTop: 0, padding: '8px 14px' }}
                  onClick={() => handleAprovar(u, 'aprovado')}
                >
                  Aprovar
                </button>
                <button
                  type="button"
                  className="btn outline"
                  style={{ width: 'auto', marginTop: 0, padding: '8px 14px', color: 'var(--red)', borderColor: 'var(--red)' }}
                  onClick={() => handleAprovar(u, 'bloqueado')}
                >
                  Bloquear
                </button>
              </div>
            </div>
          ))}

          {auditoria.length > 0 && (
            <>
              <h3 className="section-title">Auditoria de liberações</h3>
              <div className="card">
                {auditoria.map((a) => (
                  <div key={a.id} style={{ padding: '6px 0', borderBottom: '1px dashed #006C6022' }}>
                    <small>
                      <strong>{a.autorEmail}</strong> · {a.acao}: <strong>{a.alvoEmail}</strong>{' '}
                      {a.detalhe ? `(${a.detalhe})` : ''}
                    </small>
                  </div>
                ))}
              </div>
            </>
          )}

          <h3 className="section-title">Testar interface como</h3>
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
        </>
      )}

      <button type="button" className="btn outline menu-logout-btn" onClick={handleLogout}>
        Sair da conta
      </button>
    </div>
  );
}
