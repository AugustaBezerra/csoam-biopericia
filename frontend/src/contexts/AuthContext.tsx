import React, { createContext, useContext, useEffect, useState } from 'react';
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  type User,
} from 'firebase/auth';
import { doc, onSnapshot, serverTimestamp, setDoc } from 'firebase/firestore';
import { auth, db } from '../services/firebase';

export type UserRole =
  | 'Desenvolvedor'
  | 'Médico Perito'
  | 'Serviço Social'
  | 'Psicólogo'
  | 'Recepção / Secretaria'
  | 'Gestor';

export type UserStatus = 'pendente' | 'aprovado' | 'bloqueado';

export interface UserProfile {
  uid: string;
  email: string;
  nome: string;
  perfil: UserRole;
  status: UserStatus;
  aprovadoPor?: string;
}

interface AuthContextValue {
  user: User | null;
  userProfile: UserProfile | null;
  loading: boolean;
  role: UserRole;
  setRole: (role: UserRole) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, nome?: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [viewAsRole, setViewAsRole] = useState<UserRole | null>(null);

  useEffect(() => {
    let unsubProfile: (() => void) | undefined;

    const unsubAuth = onAuthStateChanged(auth, (firebaseUser) => {
      setUser(firebaseUser);
      setViewAsRole(null);
      if (unsubProfile) unsubProfile();

      if (!firebaseUser) {
        setUserProfile(null);
        setLoading(false);
        return;
      }

      unsubProfile = onSnapshot(
        doc(db, 'usuarios', firebaseUser.uid),
        (snap) => {
          if (snap.exists()) {
            setUserProfile(snap.data() as UserProfile);
          } else {
            setUserProfile({
              uid: firebaseUser.uid,
              email: firebaseUser.email ?? '',
              nome: firebaseUser.email?.split('@')[0] ?? 'Usuário',
              perfil: 'Serviço Social',
              status: 'pendente',
            });
          }
          setLoading(false);
        },
        () => {
          setLoading(false);
        }
      );
    });

    return () => {
      unsubAuth();
      if (unsubProfile) unsubProfile();
    };
  }, []);

  const login = async (email: string, password: string) => {
    await signInWithEmailAndPassword(auth, email, password);
  };

  const register = async (email: string, password: string, nome?: string) => {
    const cred = await createUserWithEmailAndPassword(auth, email, password);
    await setDoc(doc(db, 'usuarios', cred.user.uid), {
      uid: cred.user.uid,
      email: cred.user.email ?? email,
      nome: nome?.trim() || email.split('@')[0],
      perfil: 'Serviço Social',
      status: 'pendente',
      criadoEm: serverTimestamp(),
    });
  };

  const logout = async () => {
    await signOut(auth);
  };

  const realRole: UserRole = userProfile?.perfil ?? 'Médico Perito';
  const role: UserRole =
    realRole === 'Desenvolvedor' && viewAsRole ? viewAsRole : realRole;

  return (
    <AuthContext.Provider
      value={{
        user,
        userProfile,
        loading,
        role,
        setRole: setViewAsRole,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth deve ser usado dentro de AuthProvider');
  }
  return ctx;
}
