import React, { useState } from 'react';
import { FileCheck2, Upload, Download, AlertCircle, CheckCircle2 } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || 'https://csoam-api-979121346627.us-central1.run.app';

export function AtestadoCIN() {
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [rgUf, setRgUf] = useState('');
  const [fone, setFone] = useState('');
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [sucesso, setSucesso] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!arquivo) {
      setErro('Selecione o PDF do laudo médico primeiro.');
      return;
    }

    setCarregando(true);
    setErro(null);
    setSucesso(null);

    try {
      const formData = new FormData();
      formData.append('laudo', arquivo);
      if (rgUf.trim()) formData.append('rg_uf', rgUf.trim());
      if (fone.trim()) formData.append('fone', fone.trim());

      const resp = await fetch(`${API_BASE}/api/atestado-cin/gerar`, {
        method: 'POST',
        body: formData,
      });

      if (!resp.ok) {
        const errData = await resp.json().catch(() => null);
        throw new Error(errData?.detail || `Erro ${resp.status} ao gerar atestado.`);
      }

      const blob = await resp.blob();
      const disposition = resp.headers.get('Content-Disposition') || '';
      const match = disposition.match(/filename="?([^"]+)"?/i);
      const nomeArquivo = match?.[1] || 'ATESTADO_CIN_PREENCHIDO.pdf';

      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = nomeArquivo;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);

      setSucesso(`Atestado gerado e baixado: ${nomeArquivo}`);
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro inesperado ao gerar o PDF.');
    } finally {
      setCarregando(false);
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: 720, margin: '0 auto' }}>
      <div className="card" style={{ padding: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
          <FileCheck2 size={26} />
          <div>
            <h1 style={{ margin: 0, fontSize: 20 }}>Atestado Médico CIN (Polícia Civil)</h1>
            <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--muted)' }}>
              Envie o laudo médico em PDF para preencher automaticamente o formulário oficial sem alterar o layout.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 16, marginTop: 20 }}>
          <div>
            <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
              1. Laudo / Relatório Médico (PDF) *
            </label>
            <label
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '14px 16px',
                border: '1px dashed var(--border, #cbd5e1)',
                borderRadius: 8,
                cursor: 'pointer',
                background: 'var(--bg-subtle, rgba(0,0,0,0.02))',
              }}
            >
              <Upload size={18} />
              <span style={{ fontSize: 14 }}>
                {arquivo ? arquivo.name : 'Clique para selecionar o PDF do laudo...'}
              </span>
              <input
                type="file"
                accept="application/pdf,.pdf"
                style={{ display: 'none' }}
                onChange={(e) => {
                  setArquivo(e.target.files?.[0] || null);
                  setErro(null);
                  setSucesso(null);
                }}
              />
            </label>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
                RG/UF do Paciente (opcional)
              </label>
              <input
                type="text"
                placeholder="Ex: 12.345.678-9 / SP"
                value={rgUf}
                onChange={(e) => setRgUf(e.target.value)}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: 8,
                  border: '1px solid var(--border, #cbd5e1)',
                  fontSize: 14,
                }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
                Telefone do Consultório (opcional)
              </label>
              <input
                type="text"
                placeholder="Ex: (92) 99999-9999"
                value={fone}
                onChange={(e) => setFone(e.target.value)}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: 8,
                  border: '1px solid var(--border, #cbd5e1)',
                  fontSize: 14,
                }}
              />
            </div>
          </div>

          {erro && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#dc2626', fontSize: 13 }}>
              <AlertCircle size={16} />
              <span>{erro}</span>
            </div>
          )}

          {sucesso && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#16a34a', fontSize: 13 }}>
              <CheckCircle2 size={16} />
              <span>{sucesso}</span>
            </div>
          )}

          <button
            type="submit"
            className="btn"
            disabled={carregando || !arquivo}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8,
              padding: '12px 18px',
              fontWeight: 600,
            }}
          >
            <Download size={18} />
            {carregando ? 'Extraindo dados e gerando PDF...' : 'Gerar Atestado Preenchido'}
          </button>
        </form>
      </div>
    </div>
  );
}
