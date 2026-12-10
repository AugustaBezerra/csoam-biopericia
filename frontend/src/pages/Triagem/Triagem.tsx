import { useEffect, useState } from 'react';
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

const PASTAS: {
  id: Pericia['pasta'];
  titulo: string;
  subtitulo: string;
  pillClass: string;
}[] = [
  {
    id: '01',
    titulo: '01 · Em preparação (Recepção)',
    subtitulo: 'Subindo fotos e PDFs com calma. O robô não mexe aqui.',
    pillClass: 'amber',
  },
  {
    id: '02',
    titulo: '02 · Fila do Robô (Hermes)',
    subtitulo: 'Aguardando o Hermes organizar os 5 PDFs e o relatório.',
    pillClass: 'lime',
  },
  {
    id: '03',
    titulo: '03 · Pacientes Organizados (Perícia)',
    subtitulo: '5 PDFs organizados prontos para Médico, Psicólogo e Serviço Social.',
    pillClass: 'muted',
  },
];

export function Triagem({ onNavigate }: TriagemProps) {
  const [pericias, setPericias] = useState<Pericia[]>([]);

  useEffect(() => {
    const unsub = observarPericias(setPericias);
    return unsub;
  }, []);

  const moverPasta = async (p: Pericia, novaPasta: Pericia['pasta']) => {
    const novoStatus: Pericia['status'] =
      novaPasta === '01'
        ? 'Em aberto'
        : novaPasta === '02'
        ? 'Em processamento'
        : 'Concluída';
    await atualizarPastaPericia(p.id, novaPasta, novoStatus);
  };

  return (
    <div className="triagem-page">
      <div className="banner">
        <h2>Triagem Documental</h2>
        <p>Fluxo em tempo real de recebimento e processamento pelo Hermes</p>
      </div>

      {PASTAS.map((pasta) => {
        const lista = pericias.filter((p) => p.pasta === pasta.id);
        return (
          <div key={pasta.id} className="triagem-group">
            <div className="card triagem-step">
              <div>
                <strong>{pasta.titulo}</strong>
                <small>{pasta.subtitulo}</small>
              </div>
              <span className={`pill ${pasta.pillClass}`}>{lista.length} casos</span>
            </div>

            {lista.map((p) => (
              <div key={p.id} className="card triagem-case">
                <div
                  className="triagem-case-info"
                  onClick={() => onNavigate('pericias', p.id)}
                >
                  <strong>{p.pacienteNome}</strong>
                  <small>
                    {p.codigo} · {p.beneficio}
                  </small>
                </div>
                <div className="triagem-case-actions">
                  {pasta.id !== '01' && (
                    <button
                      type="button"
                      className="triagem-move-btn"
                      onClick={() => moverPasta(p, '01')}
                    >
                      Voltar p/ 01
                    </button>
                  )}
                  {pasta.id !== '02' && (
                    <button
                      type="button"
                      className="triagem-move-btn"
                      onClick={() => moverPasta(p, '02')}
                    >
                      Enviar p/ Robô (02)
                    </button>
                  )}
                  {pasta.id !== '03' && (
                    <button
                      type="button"
                      className="triagem-move-btn"
                      onClick={() => moverPasta(p, '03')}
                    >
                      Organizado (03)
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
}
