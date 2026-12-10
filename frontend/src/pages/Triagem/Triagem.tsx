import './Triagem.css';

export function Triagem() {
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
          <small>1 caso aguardando conferência de legibilidade</small>
        </div>
        <span className="pill amber">Em andamento</span>
      </div>

      <div className="card triagem-step">
        <div>
          <strong>Pasta 02 · Fila de processamento</strong>
          <small>Pronto para análise dos agentes especializados</small>
        </div>
        <span className="pill muted">0 casos</span>
      </div>
    </div>
  );
}
