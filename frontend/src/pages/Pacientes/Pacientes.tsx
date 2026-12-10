import React, { useState } from 'react';
import './Pacientes.css';

interface Paciente {
  id: string;
  nome: string;
  cpf: string;
  beneficio: string;
}

export function Pacientes() {
  const [pacientes, setPacientes] = useState<Paciente[]>([
    { id: '1', nome: 'Maria Exemplo (fictícia)', cpf: '000.000.000-00', beneficio: 'BPC-E87' },
  ]);
  const [nome, setNome] = useState('');
  const [cpf, setCpf] = useState('');
  const [beneficio, setBeneficio] = useState('BPC-E87');

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!nome.trim()) return;
    setPacientes((prev) => [
      { id: String(Date.now()), nome: nome.trim(), cpf: cpf.trim() || 'Não informado', beneficio },
      ...prev,
    ]);
    setNome('');
    setCpf('');
  };

  return (
    <div className="pacientes-page">
      <div className="banner">
        <h2>Pacientes</h2>
        <p>Cadastro e consulta de pacientes do CSOAM</p>
      </div>

      <h3 className="section-title">Novo paciente</h3>
      <form className="card" onSubmit={handleAdd}>
        <div className="fields">
          <label className="wide">
            Nome completo *
            <input value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Nome do paciente" required />
          </label>
          <label>
            CPF
            <input value={cpf} onChange={(e) => setCpf(e.target.value)} placeholder="000.000.000-00" />
          </label>
          <label>
            Espécie / Benefício
            <select value={beneficio} onChange={(e) => setBeneficio(e.target.value)}>
              <option value="BPC-E87">BPC-E87 (LOAS pessoa com deficiência)</option>
              <option value="BPC-E88">BPC-E88 (LOAS idoso)</option>
              <option value="B31">B31 (Auxílio por incapacidade temporária)</option>
              <option value="B32">B32 (Aposentadoria por incapacidade)</option>
            </select>
          </label>
        </div>
        <button type="submit" className="btn primary">
          Cadastrar paciente
        </button>
      </form>

      <h3 className="section-title">Pacientes cadastrados ({pacientes.length})</h3>
      <div className="pacientes-list">
        {pacientes.map((p) => (
          <div key={p.id} className="card paciente-item">
            <div className="paciente-avatar">{p.nome.slice(0, 2).toUpperCase()}</div>
            <div className="paciente-info">
              <strong>{p.nome}</strong>
              <small>CPF: {p.cpf} · {p.beneficio}</small>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
