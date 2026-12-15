import React, { useEffect, useRef, useState } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import {
  atualizarPastaPericia,
  observarDocumentos,
  observarPericias,
  salvarIFBrAPericia,
  salvarParecerPericia,
  type DocumentoPericia,
  type Pericia,
} from '../../services/firestore';
import { IFBrAChecklist } from '../../components/IFBrA/IFBrAChecklist';
import { canEditParecer, getAllowedTabs, type AgentTab } from '../../utils/rbac';
import { fileToBase64 } from '../../utils/file';
import './Pericias.css';

interface PericiasProps {
  selectedPericiaId?: string;
}

const CLOUD_RUN_URL = 'https://robo-triagem-csoam-2e42qjgnaa-uc.a.run.app';

export function Pericias({ selectedPericiaId }: PericiasProps) {
  const { role } = useAuth();
  const allowedTabs = getAllowedTabs(role);

  const [pericias, setPericias] = useState<Pericia[]>([]);
  const [busca, setBusca] = useState('');
  const [periciaId, setPericiaId] = useState<string | undefined>(selectedPericiaId);
  const [docs, setDocs] = useState<DocumentoPericia[]>([]);
  const [activeTab, setActiveTab] = useState<AgentTab>(allowedTabs[0]);
  const [previewDoc, setPreviewDoc] = useState<DocumentoPericia | null>(null);
  const [previewOrg, setPreviewOrg] = useState<{ nome: string; link: string } | null>(null);
  const [expandedParecer, setExpandedParecer] = useState(false);
  const [copiedParecer, setCopiedParecer] = useState(false);
  const [docFont, setDocFont] = useState('Arial, sans-serif');
  const [docSize, setDocSize] = useState('14px');
  const editorRef = useRef<HTMLDivElement | null>(null);

  const toDrivePreviewUrl = (url: string) => {
    const m = url.match(/\/file\/d\/([^/]+)/);
    return m ? `https://drive.google.com/file/d/${m[1]}/preview` : url;
  };

  const [arquivos, setArquivos] = useState<FileList | null>(null);
  const [parecerTexto, setParecerTexto] = useState('');
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState('');

  useEffect(() => {
    if (!allowedTabs.includes(activeTab)) {
      setActiveTab(allowedTabs[0]);
    }
  }, [role, allowedTabs, activeTab]);

  useEffect(() => {
    if (selectedPericiaId) setPericiaId(selectedPericiaId);
  }, [selectedPericiaId]);

  useEffect(() => {
    const unsub = observarPericias(
      (list) => {
        setPericias(list);
        setPericiaId((prev) => prev ?? list[0]?.id);
      },
      (err) => setFeedback(`Erro ao carregar perícias: ${err.message}`)
    );
    return unsub;
  }, []);

  const pericia = pericias.find((p) => p.id === periciaId) ?? pericias[0] ?? null;

  useEffect(() => {
    if (!pericia) {
      setDocs([]);
      return;
    }
    const unsub = observarDocumentos(
      pericia.id,
      setDocs,
      (err) => setFeedback(`Erro ao carregar documentos: ${err.message}`)
    );
    return unsub;
  }, [pericia?.id]);

  const normalizeParecerText = (raw: string) => {
    if (!raw) return '';
    const lines = raw.replace(/\r\n/g, '\n').split('\n');
    const out: string[] = [];
    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        if (out.length > 0 && out[out.length - 1] !== '') out.push('');
        continue;
      }
      const isHeading =
        line.startsWith('#') ||
        (line.length >= 6 &&
          line.length <= 90 &&
          line === line.toUpperCase() &&
          /[A-ZÀ-Ú]/.test(line));
      const isBullet = /^[-•*]\s/.test(line) || /^\d+[.)]\s/.test(line);
      const colonIdx = line.indexOf(':');
      const isKeyValue = colonIdx > 1 && colonIdx <= 45 && !line.startsWith('http');

      if (out.length === 0 || out[out.length - 1] === '' || isHeading || isBullet || isKeyValue) {
        if (isHeading && out.length > 0 && out[out.length - 1] !== '') {
          out.push('');
        }
        out.push(line);
      } else {
        const prev = out[out.length - 1];
        if (/[.!?;:]$/.test(prev)) {
          out.push('');
          out.push(line);
        } else {
          out[out.length - 1] = `${prev} ${line}`;
        }
      }
    }
    return out.join('\n');
  };

  useEffect(() => {
    if (pericia && activeTab !== 'Hermes · Documentos') {
      const txt = normalizeParecerText(pericia.pareceres?.[activeTab] ?? '');
      setParecerTexto(txt);
      if (editorRef.current && editorRef.current.innerText !== txt) {
        editorRef.current.innerText = txt;
      }
    }
  }, [activeTab, pericia]);

  const handleBatchUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pericia || !arquivos || arquivos.length === 0) return;
    setSaving(true);
    setFeedback('Enviando e processando com Hermes na nuvem...');
    try {
      const hoje = new Date().toISOString().slice(0, 10);
      const listaArquivos = await Promise.all(
        Array.from(arquivos).map(async (f) => ({
          nome: f.name,
          mimeType: f.type || 'application/octet-stream',
          dataDocumento: hoje,
          conteudoBase64: await fileToBase64(f),
        }))
      );
      const resp = await fetch(`${CLOUD_RUN_URL}/firebase/processar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ periciaId: pericia.id, arquivos: listaArquivos }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.erro || 'Erro no Cloud Run');
      setArquivos(null);
      setFeedback(
        `Hermes processou! Total na perícia: ${data.total_documentos ?? 0} documento(s).`
      );
    } catch (err: unknown) {
      setFeedback(err instanceof Error ? err.message : 'Erro ao enviar arquivos');
    } finally {
      setSaving(false);
    }
  };

  const handleMovePasta = async () => {
    if (!pericia) return;
    try {
      await atualizarPastaPericia(pericia.id, '02', 'Em processamento');
      setFeedback('Perícia movida para Pasta 02 · Fila de processamento.');
    } catch (err: unknown) {
      setFeedback(err instanceof Error ? err.message : 'Erro ao atualizar pasta');
    }
  };

  const handleSaveParecer = async (
    e: React.FormEvent,
    status: 'rascunho' | 'validado' = 'rascunho'
  ) => {
    e.preventDefault();
    if (!pericia) return;
    setSaving(true);
    setFeedback('');
    try {
      await salvarParecerPericia(pericia.id, activeTab, parecerTexto, status);
      setFeedback(
        status === 'validado'
          ? `Parecer de ${activeTab} VALIDADO!`
          : `Rascunho de ${activeTab} salvo no Firestore.`
      );
    } catch (err: unknown) {
      setFeedback(err instanceof Error ? err.message : 'Erro ao salvar parecer');
    } finally {
      setSaving(false);
    }
  };

  const filtradas = pericias.filter((p) => {
    const q = busca.trim().toLowerCase();
    if (!q) return true;
    return p.pacienteNome.toLowerCase().includes(q) || p.codigo.toLowerCase().includes(q);
  });

  const countLegivel = docs.filter((d) => d.legibilidade === 'legivel').length;
  const countAlerta = docs.filter((d) => d.legibilidade === 'alerta').length;
  const countIlegivel = docs.filter((d) => d.legibilidade === 'ilegivel').length;
  const countPendente = docs.filter((d) => d.legibilidade === 'pendente').length;
  const editable = canEditParecer(role, activeTab);

  return (
    <div className="pericias-page">
      <div className="banner">
        <h2>{pericia ? pericia.pacienteNome : 'Nenhuma perícia selecionada'}</h2>
        <p>
          {pericia
            ? `${pericia.codigo} · ${pericia.beneficio} · DII ${pericia.dii} · CPF ${pericia.cpf || 'A extrair'} · Idade ${pericia.idade || '—'} · CID ${pericia.cid || '—'}`
            : 'Cadastre um paciente na aba Pacientes para iniciar uma perícia.'}
        </p>
      </div>

      {feedback && (
        <div className="card" style={{ padding: 12 }}>
          <small>{feedback}</small>
        </div>
      )}

      {pericias.length > 1 && (
        <div className="card pericia-selector">
          <input
            type="search"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Filtrar perícia por nome ou código..."
          />
          <select
            value={pericia?.id ?? ''}
            onChange={(e) => {
              setPericiaId(e.target.value);
              setPreviewDoc(null);
            }}
          >
            {filtradas.map((p) => (
              <option key={p.id} value={p.id}>
                {p.codigo} · {p.pacienteNome}
              </option>
            ))}
          </select>
        </div>
      )}

      <div className="chips">
        {allowedTabs.map((tab) => {
          const st = pericia?.pareceresStatus?.[tab];
          const hasText = Boolean(pericia?.pareceres?.[tab]);
          return (
            <button
              key={tab}
              type="button"
              className={`chip ${activeTab === tab ? 'is-on' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {st === 'validado' && <span className="tab-dot validado" />}
              {st !== 'validado' && hasText && <span className="tab-dot rascunho" />}
              {tab}
            </button>
          );
        })}
      </div>

      <div
        className={
          !expandedParecer &&
          activeTab !== 'Hermes · Documentos' &&
          pericia?.arquivosOrganizados &&
          pericia.arquivosOrganizados.length > 0
            ? `pericia-split-layout ${previewOrg ? 'has-preview' : ''}`
            : ''
        }
      >
        {!expandedParecer &&
          activeTab !== 'Hermes · Documentos' &&
          pericia?.arquivosOrganizados &&
          pericia.arquivosOrganizados.length > 0 && (
          <aside className="pericia-split-sidebar">
            {!previewOrg ? (
              <div className="card">
                <strong style={{ display: 'block', marginBottom: 8, color: 'var(--forest)' }}>
                  PDFs Organizados ({pericia.arquivosOrganizados.length})
                </strong>
                {pericia.arquivosOrganizados.map((arq, idx) => (
                  <div key={idx} className="doc-row">
                    <div style={{ minWidth: 0 }}>
                      <strong style={{ fontSize: 12, overflowWrap: 'anywhere' }}>{arq.nome}</strong>
                    </div>
                    {arq.link && (
                      <button
                        type="button"
                        className="doc-view-btn"
                        onClick={() => setPreviewOrg(arq)}
                      >
                        Abrir
                      </button>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="card doc-preview-card">
                <div className="doc-preview-header">
                  <button
                    type="button"
                    className="doc-view-btn"
                    onClick={() => setPreviewOrg(null)}
                  >
                    ← Voltar para PDFs
                  </button>
                  <a href={previewOrg.link} target="_blank" rel="noreferrer">
                    Nova aba
                  </a>
                </div>
                <strong style={{ display: 'block', fontSize: 12, marginBottom: 8, color: 'var(--forest)' }}>
                  {previewOrg.nome}
                </strong>
                <iframe
                  src={toDrivePreviewUrl(previewOrg.link)}
                  title={previewOrg.nome}
                  className="doc-preview-frame doc-preview-frame-tall"
                />
              </div>
            )}
          </aside>
        )}

        <div className="pericia-split-main">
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
              {countPendente > 0 && <span className="pill muted">{countPendente} aguardando Hermes</span>}
            </div>
            {pericia && pericia.pasta === '01' && (
              <button type="button" className="btn primary" onClick={handleMovePasta}>
                Mover para 02 · Fila de processamento
              </button>
            )}
          </div>

          {pericia?.arquivosOrganizados && pericia.arquivosOrganizados.length > 0 && (
            <>
              <h3 className="section-title">
                Arquivos Organizados · 03_PACIENTES_ORGANIZADOS ({pericia.arquivosOrganizados.length})
              </h3>
              <div className="card">
                {pericia.arquivosOrganizados.map((arq, idx) => (
                  <div key={idx} className="doc-row">
                    <div>
                      <strong>{arq.nome}</strong>
                      <small>Organizado pelo Hermes no Google Drive</small>
                    </div>
                    {arq.link && (
                      <a
                        href={arq.link}
                        target="_blank"
                        rel="noreferrer"
                        className="doc-view-btn"
                      >
                        Abrir
                      </a>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}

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
                    <div className="doc-actions">
                      <span
                        className={`pill ${
                          d.legibilidade === 'legivel'
                            ? 'lime'
                            : d.legibilidade === 'alerta'
                            ? 'amber'
                            : d.legibilidade === 'ilegivel'
                            ? 'red'
                            : 'muted'
                        }`}
                      >
                        {d.legibilidade}
                      </span>
                      {d.storageUrl && (
                        <button
                          type="button"
                          className="doc-view-btn"
                          onClick={() => setPreviewDoc(previewDoc?.id === d.id ? null : d)}
                        >
                          {previewDoc?.id === d.id ? 'Fechar' : 'Visualizar'}
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          {previewDoc?.storageUrl && (
            <div className="card doc-preview-card">
              <div className="doc-preview-header">
                <strong>Visualizando: {previewDoc.nomeArquivo}</strong>
                <a href={previewDoc.storageUrl} target="_blank" rel="noreferrer">
                  Abrir em nova aba
                </a>
              </div>
              {previewDoc.mimeType?.startsWith('image/') ? (
                <img src={previewDoc.storageUrl} alt={previewDoc.nomeArquivo} className="doc-preview-img" />
              ) : (
                <iframe
                  src={previewDoc.storageUrl}
                  title={previewDoc.nomeArquivo}
                  className="doc-preview-frame"
                />
              )}
            </div>
          )}

          {editable && (
            <>
              <h3 className="section-title">Enviar documentos em lote</h3>
              <form className="card" onSubmit={handleBatchUpload}>
                <label>
                  Fotos ou PDFs (o Hermes classifica automaticamente) *
                  <input
                    type="file"
                    multiple
                    accept=".pdf,image/*"
                    onChange={(e) => setArquivos(e.target.files)}
                    required
                  />
                </label>
                <button type="submit" className="btn primary" disabled={saving || !pericia}>
                  {saving ? 'Enviando e processando...' : 'Enviar e Processar com Hermes'}
                </button>
              </form>
            </>
          )}
        </>
      ) : activeTab === 'IFBrA' ? (
        <IFBrAChecklist
          initialValues={pericia?.ifbra}
          editable={editable}
          onSave={async (vals, total) => {
            if (!pericia) return;
            await salvarIFBrAPericia(pericia.id, vals, total);
            setFeedback(`IFBrA salvo (${total} pts).`);
          }}
        />
      ) : (
        <form className="card" onSubmit={(e) => handleSaveParecer(e, 'rascunho')}>
          <div className="parecer-toolbar">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <strong>Parecer / Rascunho · {activeTab}</strong>
              {pericia?.pareceresStatus?.[activeTab] === 'validado' && (
                <span className="pill lime">Validado</span>
              )}
            </div>
            <div className="parecer-toolbar-actions">
              {parecerTexto.trim() && (
                <button
                  type="button"
                  className="doc-view-btn"
                  onClick={() => {
                    navigator.clipboard.writeText(parecerTexto);
                    setCopiedParecer(true);
                    setTimeout(() => setCopiedParecer(false), 1800);
                  }}
                >
                  {copiedParecer ? 'Copiado!' : 'Copiar'}
                </button>
              )}
              <button
                type="button"
                className="doc-view-btn"
                onClick={() => setExpandedParecer((v) => !v)}
              >
                {expandedParecer ? 'Reduzir' : 'Expandir'}
              </button>
            </div>
          </div>

          <div className="parecer-docs-toolbar">
            <select
              className="parecer-docs-select"
              value={docFont}
              onChange={(e) => setDocFont(e.target.value)}
              title="Fonte"
            >
              <option value="Arial, sans-serif">Arial</option>
              <option value="'Times New Roman', Times, serif">Times New Roman</option>
              <option value="Georgia, serif">Georgia</option>
              <option value="'Courier New', monospace">Courier New</option>
            </select>
            <select
              className="parecer-docs-select"
              value={docSize}
              onChange={(e) => setDocSize(e.target.value)}
              title="Tamanho da letra"
            >
              <option value="12px">12</option>
              <option value="14px">14</option>
              <option value="16px">16</option>
              <option value="18px">18</option>
              <option value="20px">20</option>
            </select>
            {editable && (
              <>
                <button
                  type="button"
                  className="parecer-docs-btn"
                  title="Negrito"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    document.execCommand('bold');
                  }}
                >
                  B
                </button>
                <button
                  type="button"
                  className="parecer-docs-btn"
                  title="Itálico"
                  style={{ fontStyle: 'italic' }}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    document.execCommand('italic');
                  }}
                >
                  I
                </button>
                <button
                  type="button"
                  className="parecer-docs-btn"
                  title="Sublinhado"
                  style={{ textDecoration: 'underline' }}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    document.execCommand('underline');
                  }}
                >
                  U
                </button>
                <button
                  type="button"
                  className="parecer-docs-btn"
                  title="Lista"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    document.execCommand('insertUnorderedList');
                  }}
                >
                  • Lista
                </button>
                <button
                  type="button"
                  className="parecer-docs-btn"
                  title="Alinhar à esquerda"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    document.execCommand('justifyLeft');
                  }}
                >
                  ≡ Esq
                </button>
                <button
                  type="button"
                  className="parecer-docs-btn"
                  title="Justificar"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    document.execCommand('justifyFull');
                  }}
                >
                  ≡ Just
                </button>
              </>
            )}
          </div>

          <div
            ref={editorRef}
            contentEditable={editable}
            suppressContentEditableWarning
            className={`parecer-docs-page ${expandedParecer ? 'expanded' : ''}`}
            style={{ fontFamily: docFont, fontSize: docSize }}
            onInput={(e) => setParecerTexto(e.currentTarget.innerText)}
          />
          {editable && (
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
              <button type="submit" className="btn outline" style={{ flex: 1 }} disabled={saving || !pericia}>
                {saving ? 'Salvando...' : 'Salvar rascunho'}
              </button>
              <button
                type="button"
                className="btn outline"
                style={{ flex: 1 }}
                onClick={() => window.print()}
              >
                Imprimir / Salvar PDF
              </button>
              <button
                type="button"
                className="btn primary"
                style={{ flex: 1 }}
                disabled={saving || !pericia}
                onClick={(e) => handleSaveParecer(e, 'validado')}
              >
                Validar Parecer
              </button>
            </div>
          )}
        </form>
      )}
        </div>
      </div>
    </div>
  );
}
