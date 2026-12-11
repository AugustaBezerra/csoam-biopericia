import { useEffect, useState } from 'react';

const DOMINIOS_IFBRA = [
  { id: 'sensorial', nome: '1. Sensorial (Visão / Audição)' },
  { id: 'comunicacao', nome: '2. Comunicação' },
  { id: 'mobilidade', nome: '3. Mobilidade' },
  { id: 'cuidados', nome: '4. Cuidados Pessoais' },
  { id: 'domestica', nome: '5. Vida Doméstica' },
  { id: 'trabalho', nome: '6. Educação, Trabalho e Vida Econômica' },
  { id: 'socializacao', nome: '7. Socialização e Vida Comunitária' },
];

const OPCOES_PONTUACAO = [
  { valor: 100, label: '100 · Independente' },
  { valor: 75, label: '75 · Com adaptação' },
  { valor: 50, label: '50 · Com auxílio' },
  { valor: 25, label: '25 · Dependência grave' },
];

interface IFBrAChecklistProps {
  initialValues?: Record<string, number>;
  editable: boolean;
  onSave: (values: Record<string, number>, total: number) => Promise<void>;
}

export function IFBrAChecklist({ initialValues, editable, onSave }: IFBrAChecklistProps) {
  const [valores, setValores] = useState<Record<string, number>>(initialValues ?? {});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setValores(initialValues ?? {});
  }, [initialValues]);

  const total = DOMINIOS_IFBRA.reduce((acc, d) => acc + (valores[d.id] ?? 100), 0);

  const handleSave = async () => {
    setSaving(true);
    try {
      await onSave(valores, total);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <strong>Avaliação Funcional · IFBrA (7 Domínios)</strong>
        <span className="pill lime">Total: {total} pts</span>
      </div>

      <div className="fields">
        {DOMINIOS_IFBRA.map((dom) => (
          <label key={dom.id}>
            {dom.nome}
            <select
              disabled={!editable}
              value={valores[dom.id] ?? 100}
              onChange={(e) =>
                setValores((prev) => ({ ...prev, [dom.id]: Number(e.target.value) }))
              }
            >
              {OPCOES_PONTUACAO.map((op) => (
                <option key={op.valor} value={op.valor}>
                  {op.label}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>

      {editable && (
        <button type="button" className="btn primary" disabled={saving} onClick={handleSave}>
          {saving ? 'Salvando IFBrA...' : 'Salvar pontuação IFBrA'}
        </button>
      )}
    </div>
  );
}
