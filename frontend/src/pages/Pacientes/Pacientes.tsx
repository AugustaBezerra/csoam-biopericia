import React, { useEffect, useState } from 'react';
import {
  criarPaciente,
  criarPericia,
  observarPacientes,
  type Paciente,
} from '../../services/firestore';
import './Pacientes.css';

const CLOUD_RUN_URL = 'https://robo-triagem-csoam-2e42qjgnaa-uc.a.run.app';

export function Pacientes() {
  const [pacientes, setPacientes] = useState<Paciente[]>([]);
  const [busca, setBusca] = useState('');
  const [nome, setNome] = useState('');
  const [beneficio, setBeneficio] = useState('BPC-E87');
  const [origem, setOrigem] = useState('CSOAM');
  const [arquivos, setArquivos] = useState<FileList | null>(null);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState('');

  useEffect(() => {
    const unsub = observarPacientes(
      setPacientes,
      (err) => setFeedback(`Erro ao carregar pacientes: ${err.message}`)
    );
    return unsub;
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nome.trim()) return;
    setSaving(true);
    setFeedback('');
    try {
      const pacienteId = await criarPaciente({
        nome: nome.trim(),
        cpf: 'A extrair pelo Hermes',
        beneficio,
      });
      const agora = new Date();
      const meses = [
        'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
        'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
      ];
      const mesAtendimento = `${meses[agora.getMonth()]} de ${agora.getFullYear()}`;
      const periciaId = await criarPericia({
        codigo: `PER-${agora.getFullYear()}-${String(pacientes.length + 1).padStart(3, '0')}`,
        pacienteId,
        pacienteNome: nome.trim(),
        beneficio,
        origem,
        mesAtendimento,
        dii: 'A definir',
        pasta: '01',
        status: 'Em aberto',
        ifbraStatus: 'IFBrA incompleto',
      });

      if (arquivos && arquivos.length > 0) {
        const hoje = new Date().toISOString().slice(0, 10);
        const listaArquivos = Array.from(arquivos).map((f) => ({
          nome: f.name,
          mimeType: f.type || 'application/octet-stream',
          dataDocumento: hoje,
        }));
        await fetch(`${CLOUD_RUN_URL}/firebase/processar`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ periciaId, arquivos: listaArquivos }),
        });
      }

      setNome('');
      setArquivos(null);
      setFeedback('Paciente cadastrado e arquivos enviados para triagem do Hermes.');
    } catch (err: unknown) {
      setFeedback(err instanceof Error ? err.message : 'Erro ao salvar no Firestore');
    } finally {
      setSaving(false);
    }
  };

  const filtrados = pacientes.filter((p) => {
    const q = busca.trim().toLowerCase();
    if (!q) return true;
    return (
      p.nome.toLowerCase().includes(q) ||
      p.cpf.toLowerCase().includes(q) ||
      p.beneficio.toLowerCase().includes(q)
    );
  });

  return (
    <div className="pacientes-page">
      <div className="banner">
        <h2>Pacientes</h2>
        <p>Cadastro rápido: suba os documentos e o Hermes extrai CPF, datas e categorias</p>
      </div>

      <h3 className="section-title">Novo atendimento em lote</h3>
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
            Espécie / Benefício
            <select value={beneficio} onChange={(e) => setBeneficio(e.target.value)}>
              <option value="BPC-E87">BPC-E87 (LOAS pessoa com deficiência)</option>
              <option value="BPC-E88">BPC-E88 (LOAS idoso)</option>
              <option value="B31">B31 (Auxílio por incapacidade temporária)</option>
              <option value="B32">B32 (Aposentadoria por incapacidade)</option>
            </select>
          </label>
          <label>
            Local / Origem
            <select value={origem} onChange={(e) => setOrigem(e.target.value)}>
              <option value="CSOAM">CSOAM</option>
              <option value="OrientaPrev">OrientaPrev</option>
              <option value="Silves">Silves</option>
              <option value="Mutirão">Mutirão</option>
            </select>
          </label>
          <label className="wide">
            Documentos do paciente (PDFs ou fotos em lote)
            <input
              type="file"
              multiple
              accept=".pdf,image/*"
              onChange={(e) => setArquivos(e.target.files)}
            />
          </label>
        </div>
        {feedback && <small style={{ marginTop: 10 }}>{feedback}</small>}
        <button type="submit" className="btn primary" disabled={saving}>
          {saving ? 'Enviando...' : 'Cadastrar paciente e enviar documentos'}
        </button>
      </form>

      <h3 className="section-title">Pacientes cadastrados ({filtrados.length})</h3>
      <div className="card" style={{ padding: 12 }}>
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Buscar por nome, CPF ou benefício..."
        />
      </div>

      <div className="pacientes-list">
        {filtrados.map((p) => (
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
