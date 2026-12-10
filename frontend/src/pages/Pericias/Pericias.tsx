import React, { useEffect, useState } from 'react';
import {
  atualizarPastaPericia,
  criarDocumento,
  listarDocumentos,
  listarPericias,
  salvarParecerPericia,
  type DocumentoPericia,
  type Pericia,
} from '../../services/firestore';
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

interface PericiasProps {
  selectedPericiaId?: string;
}

export function Pericias({ selectedPericiaId }: PericiasProps) {
  const [pericias, setPericias] = useState<Pericia[]>([]);
  const [pericia, setPericia] = useState<Pericia | null>(null);
  const [docs, setDocs] = useState<DocumentoPericia[]>([]);
  const [activeTab, setActiveTab] = useState<string>('Hermes · Documentos');

  const [nomeArquivo, setNomeArquivo] = useState('');
  const [categoria, setCategoria] = useState('');
  const [dataDoc, setDataDoc] = useState('');
  const [legibilidade, setLegibilidade] = useState<'legivel' | 'alerta' | 'ilegivel' | ''>('');
  const [paginas, setPaginas] = useState(1);
  const [parecerTexto, setParecerTexto] = useState('');
  const [saving, setSaving] = useState(false);

  const loadData = async () => {
    try {
      const list = await listarPericias();
      setPericias(list);
      const current =
        (selectedPericiaId ? list.find((p) => p.id === selectedPericiaId) : null) ??
        list[0] ??
        null;
      setPericia(current);
      if (current) {
        const docList = await listarDocumentos(current.id);
        setDocs(docList);
      }
    } catch {
      // Silencioso se offline
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedPericiaId]);

  useEffect(() => {
    if (pericia && activeTab !== 'Hermes · Documentos') {
      setParecerTexto(pericia.pareceres?.[activeTab] ?? '');
    }
  }, [activeTab, pericia]);

  const handleRegisterDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pericia || !legibilidade) return;
    setSaving(true);
    try {
      await criarDocumento({
        periciaId: pericia.id,
        nomeArquivo: nomeArquivo || 'Documento sem nome',
        categoria: categoria || 'laudo',
        dataDocumento: dataDoc,
        legibilidade,
        paginas,
      });
      setNomeArquivo('');
      setCategoria('');
      setDataDoc('');
      setLegibilidade('');
      setPaginas(1);
      const docList = await listarDocumentos(pericia.id);
      setDocs(docList);
    } finally {
      setSaving(false);
    }
  };

  const handleMovePasta = async () => {
    if (!pericia) return;
    await atualizarPastaPericia(pericia.id, '02', 'Em processamento');
    await loadData();
  };

  const handleSaveParecer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pericia) return;
    setSaving(true);
    try {
      await salvarParecerPericia(pericia.id, activeTab, parecerTexto);
      await loadData();
    } finally {
      setSaving(false);
    }
  };

  const countLegivel = docs.filter((d) => d.legibilidade === 'legivel').length;
  const countAlerta = docs.filter((d) => d.legibilidade === 'alerta').length;
  const countIlegivel = docs.filter((d) => d.legibilidade === 'ilegivel').length;

  return (
    <div className="pericias-page">
      <div className="banner">
        <h2>{pericia ? pericia.pacienteNome : 'Nenhuma perícia selecionada'}</h2>
        <p>
          {pericia
            ? `${pericia.codigo} · ${pericia.beneficio} · DII ${pericia.dii}`
            : 'Cadastre um paciente na aba Pacientes para iniciar uma perícia.'}
        </p>
      </div>

      {pericias.length > 1 && (
        <div className="card">
          <label>
            Selecionar perícia
            <select
              value={pericia?.id ?? ''}
              onChange={(e) => {
                const found = pericias.find((p) => p.id === e.target.value) ?? null;
                setPericia(found);
                if (found) {
                  listarDocumentos(found.id).then(setDocs).catch(() => {});
                }
              }}
            >
              {pericias.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.codigo} · {p.pacienteNome}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}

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
            <strong className="pericia-folder-title">
              Pasta {pericia?.pasta ?? '01'} · {pericia?.status ?? 'Em preparação'}
            </strong>
            <div className="tags">
              <span className="pill lime">{countLegivel} legíveis</span>
              <span className="pill amber">{countAlerta} em alerta</span>
              <span className="pill red">{countIlegivel} ilegíveis</span>
            </div>
            {pericia && pericia.pasta === '01' && (
              <button type="button" className="btn primary" onClick={handleMovePasta}>
                Mover para 02 · Fila de processamento
              </button>
            )}
          </div>

          {docs.length > 0 && (
            <>
              <h3 className="section-title">Documentos registrados ({docs.length})</h3>
              <div className="card">
                {docs.map((d) => (
                  <div key={d.id} className="doc-row">
                    <div>
                      <strong>{d.nomeArquivo}</strong>
                      <small>
                        {d.categoria} · {d.dataDocumento} · {d.paginas} pág.
                      </small>
                    </div>
                    <span
                      className={`pill ${
                        d.legibilidade === 'legivel'
                          ? 'lime'
                          : d.legibilidade === 'alerta'
                          ? 'amber'
                          : 'red'
                      }`}
                    >
                      {d.legibilidade}
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}

          <h3 className="section-title">Adicionar documento</h3>
          <form className="card" onSubmit={handleRegisterDoc}>
            <div className="fields">
              <label className="wide">
                Fotos ou PDFs *
                <input
                  type="file"
                  onChange={(e) => setNomeArquivo(e.target.files?.[0]?.name ?? '')}
                />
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
                <input
                  type="date"
                  value={dataDoc}
                  onChange={(e) => setDataDoc(e.target.value)}
                  required
                />
              </label>

              <label>
                Legibilidade (semáforo) *
                <select
                  value={legibilidade}
                  onChange={(e) =>
                    setLegibilidade(e.target.value as 'legivel' | 'alerta' | 'ilegivel' | '')
                  }
                  required
                >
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

            <button type="submit" className="btn primary" disabled={saving || !pericia}>
              {saving ? 'Registrando...' : 'Registrar'}
            </button>
          </form>
        </>
      ) : (
        <form className="card" onSubmit={handleSaveParecer}>
          <label>
            Parecer / Anotações · {activeTab}
            <textarea
              rows={6}
              value={parecerTexto}
              onChange={(e) => setParecerTexto(e.target.value)}
              placeholder={`Registre o parecer ou observações de ${activeTab}...`}
            />
          </label>
          <button type="submit" className="btn primary" disabled={saving || !pericia}>
            {saving ? 'Salvando...' : `Salvar parecer (${activeTab})`}
          </button>
        </form>
      )}
    </div>
  );
}
