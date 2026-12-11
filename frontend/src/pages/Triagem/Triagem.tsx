import { useEffect, useState } from 'react';
import { Folder, ChevronRight, ArrowLeft } from 'lucide-react';
import {
  atualizarPastaPericia,
  observarPericias,
  type Pericia,
} from '../../services/firestore';
import type { PageId } from '../Home/Home';
import './Triagem.css';

interface TriagemProps {
  onNavigate: (page: PageId, periciaId?: string) => void;
}

const PASTAS_RAIZ: {
  id: Pericia['pasta'];
  titulo: string;
  subtitulo: string;
  pillClass: string;
}[] = [
  {
    id: '01',
    titulo: '01_EM_PREPARACAO',
    subtitulo: 'Recepção sobe fotos e PDFs com calma. O robô não mexe aqui.',
    pillClass: 'amber',
  },
  {
    id: '02',
    titulo: '02_FILA_PROCESSAR',
    subtitulo: 'Aguardando o Hermes organizar os 5 PDFs e o Arquivo 0.',
    pillClass: 'lime',
  },
  {
    id: '03',
    titulo: '03_PACIENTES_ORGANIZADOS',
    subtitulo: 'Organizados por Local/Origem e Mês · Prontos para Perícia.',
    pillClass: 'muted',
  },
];

export function Triagem({ onNavigate }: TriagemProps) {
  const [pericias, setPericias] = useState<Pericia[]>([]);
  const [pastaAberta, setPastaAberta] = useState<Pericia['pasta'] | null>(null);
  const [localAberto, setLocalAberto] = useState<string | null>(null);
  const [mesAberto, setMesAberto] = useState<string | null>(null);

  useEffect(() => {
    const unsub = observarPericias(setPericias);
    return unsub;
  }, []);

  const moverPasta = async (p: Pericia, novaPasta: Pericia['pasta']) => {
    const novoStatus: Pericia['status'] =
      novaPasta === '01' ? 'Em aberto' : 'Em processamento';
    await atualizarPastaPericia(p.id, novaPasta, novoStatus);
  };

  const listaDaPasta = pastaAberta ? pericias.filter((p) => p.pasta === pastaAberta) : [];

  const getOrigem = (p: Pericia) => p.origem || 'CSOAM';
  const getMes = (p: Pericia) => p.mesAtendimento || 'Dezembro de 2026';

  const locais = Array.from(new Set(listaDaPasta.map(getOrigem))).filter(
    (loc) => !loc.toUpperCase().includes('ALDRYA')
  );

  const casosDoLocal = localAberto
    ? listaDaPasta.filter((p) => getOrigem(p) === localAberto)
    : listaDaPasta;

  const meses = Array.from(new Set(casosDoLocal.map(getMes)));

  const casosDoMes = mesAberto
    ? casosDoLocal.filter((p) => getMes(p) === mesAberto)
    : casosDoLocal;

  return (
    <div className="triagem-page">
      <div className="banner">
        <h2>Triagem · Pastas do Drive</h2>
        <p>Estrutura espelhada do Drive: Pasta → Origem → Mês → Paciente</p>
      </div>

      {!pastaAberta ? (
        <div className="triagem-folders-grid">
          {PASTAS_RAIZ.map((pasta) => {
            const count = pericias.filter((p) => p.pasta === pasta.id).length;
            return (
              <button
                key={pasta.id}
                type="button"
                className="card triagem-folder-card"
                onClick={() => {
                  setPastaAberta(pasta.id);
                  setLocalAberto(null);
                  setMesAberto(null);
                }}
              >
                <div className="triagem-folder-top">
                  <Folder size={28} color="var(--forest)" />
                  <span className={`pill ${pasta.pillClass}`}>{count} caso(s)</span>
                </div>
                <strong>{pasta.titulo}</strong>
                <small>{pasta.subtitulo}</small>
              </button>
            );
          })}
        </div>
      ) : (
        <>
          <div className="triagem-breadcrumb">
            <button
              type="button"
              className="triagem-back-btn"
              onClick={() => {
                if (mesAberto) {
                  setMesAberto(null);
                } else if (localAberto) {
                  setLocalAberto(null);
                } else {
                  setPastaAberta(null);
                }
              }}
            >
              <ArrowLeft size={16} /> Voltar
            </button>
            <span>
              Drive / {PASTAS_RAIZ.find((p) => p.id === pastaAberta)?.titulo}
              {localAberto ? ` / ${localAberto}` : ''}
              {mesAberto ? ` / ${mesAberto}` : ''}
            </span>
          </div>

          {pastaAberta === '03' && !localAberto ? (
            <div className="triagem-folders-grid">
              {locais.length === 0 ? (
                <div className="card">
                  <small>Nenhum paciente organizado ainda.</small>
                </div>
              ) : (
                locais.map((loc) => {
                  const qtd = listaDaPasta.filter((p) => getOrigem(p) === loc).length;
                  return (
                    <button
                      key={loc}
                      type="button"
                      className="card triagem-folder-card"
                      onClick={() => setLocalAberto(loc)}
                    >
                      <div className="triagem-folder-top">
                        <Folder size={26} color="var(--forest)" />
                        <span className="pill lime">{qtd}</span>
                      </div>
                      <strong>{loc}</strong>
                      <small>Abrir pastas por mês</small>
                    </button>
                  );
                })
              )}
            </div>
          ) : pastaAberta === '03' && localAberto && !mesAberto ? (
            <div className="triagem-folders-grid">
              {meses.map((mes) => {
                const qtd = casosDoLocal.filter((p) => getMes(p) === mes).length;
                return (
                  <button
                    key={mes}
                    type="button"
                    className="card triagem-folder-card"
                    onClick={() => setMesAberto(mes)}
                  >
                    <div className="triagem-folder-top">
                      <Folder size={26} color="var(--forest)" />
                      <span className="pill lime">{qtd}</span>
                    </div>
                    <strong>{mes}</strong>
                    <small>Ver pacientes atendidos neste mês</small>
                  </button>
                );
              })}
            </div>
          ) : casosDoMes.length === 0 ? (
            <div className="card">
              <small>Esta pasta está vazia no momento.</small>
            </div>
          ) : (
            casosDoMes.map((p) => (
              <div key={p.id} className="card triagem-case">
                <div
                  className="triagem-case-info"
                  onClick={() => onNavigate('pericias', p.id)}
                >
                  <strong>{p.pacienteNome}</strong>
                  <small>
                    {p.codigo} · {getOrigem(p)} · {getMes(p)}
                  </small>
                </div>
                <div className="triagem-case-actions">
                  {pastaAberta !== '01' && (
                    <button
                      type="button"
                      className="triagem-move-btn"
                      onClick={() => moverPasta(p, '01')}
                    >
                      Voltar p/ 01
                    </button>
                  )}
                  {pastaAberta !== '02' && (
                    <button
                      type="button"
                      className="triagem-move-btn"
                      onClick={() => moverPasta(p, '02')}
                    >
                      Enviar p/ Robô (02)
                    </button>
                  )}
                  <button
                    type="button"
                    className="triagem-move-btn"
                    onClick={() => onNavigate('pericias', p.id)}
                  >
                    Abrir <ChevronRight size={14} style={{ verticalAlign: 'middle' }} />
                  </button>
                </div>
              </div>
            ))
          )}
        </>
      )}
    </div>
  );
}
