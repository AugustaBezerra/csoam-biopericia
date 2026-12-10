import React, { useState } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import './Login.css';

interface LoginProps {
  onDemoEnter?: () => void;
}

export function Login({ onDemoEnter }: LoginProps) {
  const { login, register } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isRegister, setIsRegister] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (isRegister) {
        await register(email, password);
      } else {
        await login(email, password);
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Erro ao autenticar';
      setError(message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-wrapper">
      <p className="login-demo-note">Demonstração. Não insira dados reais de pacientes.</p>
      <div className="card login-card">
        <img src="./logo-csoa.png" alt="CSOAM" className="login-logo" />
        <h2 className="login-title">BioPerícia AI</h2>

        <form onSubmit={handleSubmit} className="login-form">
          <label>
            E-mail *
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="seu@email.com"
            />
          </label>

          <label>
            Senha *
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••"
            />
          </label>

          {error && <p className="login-error">{error}</p>}

          <button type="submit" className="btn primary" disabled={submitting}>
            {submitting ? 'Aguarde...' : isRegister ? 'Cadastrar' : 'Entrar'}
          </button>
        </form>

        <button
          type="button"
          className="login-toggle"
          onClick={() => {
            setIsRegister(!isRegister);
            setError('');
          }}
        >
          {isRegister ? 'Já tenho conta · Entrar' : 'Cadastrar novo usuário'}
        </button>

        {onDemoEnter && (
          <button type="button" className="btn outline login-demo-btn" onClick={onDemoEnter}>
            Entrar em modo demonstração
          </button>
        )}

        <small className="login-footer">
          Conectado ao projeto Firebase <strong>csoam-7381f</strong>.
        </small>
      </div>
    </div>
  );
}
