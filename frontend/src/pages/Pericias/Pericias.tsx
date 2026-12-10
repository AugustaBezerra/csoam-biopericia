import React, { useState } from 'react';
import './Pericias.css';

const AGENT_TABS = [
  'Hermes · Documentos',
  'Asclépio',
  'Têmis',
  'Psique',
  'Héstia',
  'IFBrA',
  'Íris',
  'Relatórios',
] as const;

export function Pericias() {
  const [activeTab, setActiveTab] = useState<string>('Hermes · Documentos');
  const [categoria, setCategoria] = useState('');
  const [dataDoc, setDataDoc] = useState('');
  const [legibilidade, setLegibilidade] = useState('');
  const [paginas, setPaginas] = useState(1);

  const handleRegister = (e: React.FormEvent) => {
    e.preventDefault();
    setCategoria('');
    setDataDoc('');
    setLegibilidade('');
    setPaginas(1);
  };

  return (
    <div className="pericias-page">
      <div className="banner">
        <h2>Maria Exemplo (fictícia)</h2>
        <p>PER-2026-001 · BPC-E87 (LOAS pessoa com deficiência) · DII 01/02/2024</p>
      </div>

      <div className="chips">
        {AGENT_TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            className={`chip ${activeTab === tab ? 'is-on' : ''}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === 'Hermes · Documentos' ? (
        <>
          <div className="card">
            <strong className="pericia-folder-title">Pasta 01 · Em preparação</strong>
            <div className="tags">
              <span className="pill lime">1 legíveis</span>
              <span className="pill amber">1 em alerta</span>
              <span className="pill red">1 ilegíveis</span>
            </div>
            <button type="button" className="btn primary">
              Mover para 02 · Fila de processamento
            </button>
          </div>

          <h3 className="section-title">Adicionar documento</h3>
          <form className="card" onSubmit={handleRegister}>
            <div className="fields">
              <label className="wide">
                Fotos ou PDFs *
                <input type="file" multiple />
              </label>

              <label>
                Categoria
                <select value={categoria} onChange={(e) => setCategoria(e.target.value)}>
                  <option value="">Selecione</option>
                  <option value="laudo">Laudo médico</option>
                  <option value="exame">Exame complementar</option>
                  <option value="receita">Receita / Prontuário</option>
                  <option value="social">Documento social</option>
                </select>
              </label>

              <label>
                Data do documento *
                <input type="date" value={dataDoc} onChange={(e) => setDataDoc(e.target.value)} required />
              </label>

              <label>
                Legibilidade (semáforo)
                <select value={legibilidade} onChange={(e) => setLegibilidade(e.target.value)}>
                  <option value="">Selecione</option>
                  <option value="legivel">Verde · Legível</option>
                  <option value="alerta">Amarelo · Em alerta</option>
                  <option value="ilegivel">Vermelho · Ilegível</option>
                </select>
              </label>

              <label>
                Páginas
                <input
                  type="number"
                  min={1}
                  value={paginas}
                  onChange={(e) => setPaginas(Number(e.target.value) || 1)}
                />
              </label>
            </div>

            <button type="submit" className="btn primary">
              Registrar
            </button>
          </form>
        </>
      ) : (
        <div className="card">
          <strong>{activeTab}</strong>
          <small>Módulo preparado para integração com o backend e agentes do CSOAM.</small>
        </div>
      )}
    </div>
  );
}
