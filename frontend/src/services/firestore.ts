import {
  addDoc,
  collection,
  doc,
  getDocs,
  orderBy,
  query,
  serverTimestamp,
  updateDoc,
  where,
} from 'firebase/firestore';
import { db } from './firebase';

export interface Paciente {
  id: string;
  nome: string;
  cpf: string;
  beneficio: string;
  criadoEm?: unknown;
}

export interface Pericia {
  id: string;
  codigo: string;
  pacienteId: string;
  pacienteNome: string;
  beneficio: string;
  dii: string;
  pasta: '01' | '02' | '03';
  status: 'Em aberto' | 'Em processamento' | 'Concluída';
  ifbraStatus: string;
  pareceres?: Record<string, string>;
  criadoEm?: unknown;
}

export interface DocumentoPericia {
  id: string;
  periciaId: string;
  nomeArquivo: string;
  categoria: string;
  dataDocumento: string;
  legibilidade: 'legivel' | 'alerta' | 'ilegivel';
  paginas: number;
  criadoEm?: unknown;
}

export async function listarPacientes(): Promise<Paciente[]> {
  const q = query(collection(db, 'pacientes'), orderBy('criadoEm', 'desc'));
  const snap = await getDocs(q);
  return snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<Paciente, 'id'>) }));
}

export async function criarPaciente(data: Omit<Paciente, 'id' | 'criadoEm'>): Promise<string> {
  const ref = await addDoc(collection(db, 'pacientes'), {
    ...data,
    criadoEm: serverTimestamp(),
  });
  return ref.id;
}

export async function listarPericias(): Promise<Pericia[]> {
  const q = query(collection(db, 'pericias'), orderBy('criadoEm', 'desc'));
  const snap = await getDocs(q);
  return snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<Pericia, 'id'>) }));
}

export async function criarPericia(data: Omit<Pericia, 'id' | 'criadoEm'>): Promise<string> {
  const ref = await addDoc(collection(db, 'pericias'), {
    ...data,
    criadoEm: serverTimestamp(),
  });
  return ref.id;
}

export async function atualizarPastaPericia(
  periciaId: string,
  pasta: Pericia['pasta'],
  status: Pericia['status']
): Promise<void> {
  await updateDoc(doc(db, 'pericias', periciaId), { pasta, status });
}

export async function salvarParecerPericia(
  periciaId: string,
  agente: string,
  texto: string
): Promise<void> {
  await updateDoc(doc(db, 'pericias', periciaId), {
    [`pareceres.${agente}`]: texto,
  });
}

export async function listarDocumentos(periciaId?: string): Promise<DocumentoPericia[]> {
  const col = collection(db, 'documentos');
  const q = periciaId
    ? query(col, where('periciaId', '==', periciaId))
    : query(col, orderBy('criadoEm', 'desc'));
  const snap = await getDocs(q);
  return snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<DocumentoPericia, 'id'>) }));
}

export async function criarDocumento(
  data: Omit<DocumentoPericia, 'id' | 'criadoEm'>
): Promise<string> {
  const ref = await addDoc(collection(db, 'documentos'), {
    ...data,
    criadoEm: serverTimestamp(),
  });
  return ref.id;
}
