import { useEffect, useState } from 'react';
import { listarPericias, type Pericia } from '../../services/firestore';
import './Triagem.css';

export function Triagem() {
  const [pericias, setPericias] = useState<Pericia[]>([]);

  useEffect(() => {
    listarPericias()
      .then(setPericias)
      .catch(() => {});
  }, []);

  const pasta01 = pericias.filter((p) => p.pasta === '01').length;
  const pasta02 = pericias.filter((p) => p.pasta === '02').length;
  const pasta03 = pericias.filter((p) => p.pasta === '03').length;

  return (
    <div className="triagem-page">
      <div className="banner">
        <h2>Triagem Documental</h2>
        <p>Fluxo de recebimento e conferência inicial de documentos</p>
      </div>

      <h3 className="section-title">Etapas da triagem</h3>
      <div className="card triagem-step">
        <div>
          <strong>Pasta 01 · Em preparação</strong>
          <small>Casos aguardando conferência de legibilidade</small>
        </div>
        <span className="pill amber">{pasta01} casos</span>
      </div>

      <div className="card triagem-step">
        <div>
          <strong>Pasta 02 · Fila de processamento</strong>
          <small>Prontos para análise dos agentes especializados</small>
        </div>
        <span className="pill lime">{pasta02} casos</span>
      </div>

      <div className="card triagem-step">
        <div>
          <strong>Pasta 03 · Concluídas</strong>
          <small>Pareceres e relatórios finalizados</small>
        </div>
        <span className="pill muted">{pasta03} casos</span>
      </div>
    </div>
  );
}
