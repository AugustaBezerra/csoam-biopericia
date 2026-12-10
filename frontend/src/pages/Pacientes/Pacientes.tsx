import React, { useEffect, useState } from 'react';
import {
  criarPaciente,
  criarPericia,
  listarPacientes,
  type Paciente,
} from '../../services/firestore';
import './Pacientes.css';

export function Pacientes() {
  const [pacientes, setPacientes] = useState<Paciente[]>([]);
  const [nome, setNome] = useState('');
  const [cpf, setCpf] = useState('');
  const [beneficio, setBeneficio] = useState('BPC-E87');
  const [dii, setDii] = useState('');
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState('');

  const loadPacientes = async () => {
    try {
      const list = await listarPacientes();
      setPacientes(list);
    } catch {
      // Silencioso se offline
    }
  };

  useEffect(() => {
    loadPacientes();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nome.trim()) return;
    setSaving(true);
    setFeedback('');
    try {
      const pacienteId = await criarPaciente({
        nome: nome.trim(),
        cpf: cpf.trim() || 'Não informado',
        beneficio,
      });
      await criarPericia({
        codigo: `PER-${new Date().getFullYear()}-${String(pacientes.length + 1).padStart(3, '0')}`,
        pacienteId,
        pacienteNome: nome.trim(),
        beneficio,
        dii: dii || new Date().toISOString().slice(0, 10),
        pasta: '01',
        status: 'Em aberto',
        ifbraStatus: 'IFBrA incompleto',
      });
      setNome('');
      setCpf('');
      setDii('');
      setFeedback('Paciente e perícia inicial salvos no Firestore.');
      await loadPacientes();
    } catch (err: unknown) {
      setFeedback(err instanceof Error ? err.message : 'Erro ao salvar no Firestore');
    } finally {
      setSaving(false);
    }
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
            <input
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder="Nome do paciente"
              required
            />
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
          <label>
            DII (Data de Início da Incapacidade)
            <input type="date" value={dii} onChange={(e) => setDii(e.target.value)} />
          </label>
        </div>
        {feedback && <small style={{ marginTop: 10 }}>{feedback}</small>}
        <button type="submit" className="btn primary" disabled={saving}>
          {saving ? 'Salvando...' : 'Cadastrar paciente e abrir perícia'}
        </button>
      </form>

      <h3 className="section-title">Pacientes cadastrados ({pacientes.length})</h3>
      <div className="pacientes-list">
        {pacientes.map((p) => (
          <div key={p.id} className="card paciente-item">
            <div className="paciente-avatar">{p.nome.slice(0, 2).toUpperCase()}</div>
            <div className="paciente-info">
              <strong>{p.nome}</strong>
              <small>
                CPF: {p.cpf} · {p.beneficio}
              </small>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
