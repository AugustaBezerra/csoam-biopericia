import {
  addDoc,
  collection,
  doc,
  getDocs,
  onSnapshot,
  orderBy,
  query,
  serverTimestamp,
  updateDoc,
  where,
  type Unsubscribe,
} from 'firebase/firestore';
import { getDownloadURL, ref, uploadBytes } from 'firebase/storage';
import { db, storage } from './firebase';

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
  origem?: string;
  mesAtendimento?: string;
  dii: string;
  cpf?: string;
  idade?: string;
  cid?: string;
  pasta: '01' | '02' | '03';
  status: 'Em aberto' | 'Em processamento' | 'Concluída';
  ifbraStatus: string;
  arquivosOrganizados?: { nome: string; link: string }[];
  pareceres?: Record<string, string>;
  pareceresStatus?: Record<string, 'rascunho' | 'validado'>;
  ifbra?: Record<string, number>;
  criadoEm?: unknown;
}

export interface DocumentoPericia {
  id: string;
  periciaId: string;
  nomeArquivo: string;
  storageUrl?: string;
  mimeType?: string;
  categoria: string;
  dataDocumento: string;
  legibilidade: 'legivel' | 'alerta' | 'ilegivel' | 'pendente';
  paginas: number;
  criadoEm?: unknown;
}

export async function uploadDocumentoArquivo(
  periciaId: string,
  file: File
): Promise<{ storageUrl: string; mimeType: string }> {
  const safeName = `${Date.now()}_${file.name.replace(/[^a-zA-Z0-9._-]/g, '_')}`;
  const storageRef = ref(storage, `pericias/${periciaId}/${safeName}`);
  await uploadBytes(storageRef, file);
  const storageUrl = await getDownloadURL(storageRef);
  return { storageUrl, mimeType: file.type || 'application/octet-stream' };
}

export function observarPacientes(
  onData: (list: Paciente[]) => void,
  onError?: (err: Error) => void
): Unsubscribe {
  const q = query(collection(db, 'pacientes'), orderBy('criadoEm', 'desc'));
  return onSnapshot(
    q,
    (snap) => onData(snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<Paciente, 'id'>) }))),
    (err) => onError?.(err)
  );
}

export function observarPericias(
  onData: (list: Pericia[]) => void,
  onError?: (err: Error) => void
): Unsubscribe {
  const q = query(collection(db, 'pericias'), orderBy('criadoEm', 'desc'));
  return onSnapshot(
    q,
    (snap) => onData(snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<Pericia, 'id'>) }))),
    (err) => onError?.(err)
  );
}

export function observarDocumentos(
  periciaId: string | undefined,
  onData: (list: DocumentoPericia[]) => void,
  onError?: (err: Error) => void
): Unsubscribe {
  const col = collection(db, 'documentos');
  const q = periciaId
    ? query(col, where('periciaId', '==', periciaId))
    : query(col, orderBy('criadoEm', 'desc'));
  return onSnapshot(
    q,
    (snap) =>
      onData(snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<DocumentoPericia, 'id'>) }))),
    (err) => onError?.(err)
  );
}

export async function listarPacientes(): Promise<Paciente[]> {
  const q = query(collection(db, 'pacientes'), orderBy('criadoEm', 'desc'));
  const snap = await getDocs(q);
  return snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<Paciente, 'id'>) }));
}

export async function criarPaciente(data: Omit<Paciente, 'id' | 'criadoEm'>): Promise<string> {
  const refDoc = await addDoc(collection(db, 'pacientes'), {
    ...data,
    criadoEm: serverTimestamp(),
  });
  return refDoc.id;
}

export async function listarPericias(): Promise<Pericia[]> {
  const q = query(collection(db, 'pericias'), orderBy('criadoEm', 'desc'));
  const snap = await getDocs(q);
  return snap.docs.map((d) => ({ id: d.id, ...(d.data() as Omit<Pericia, 'id'>) }));
}

export async function criarPericia(data: Omit<Pericia, 'id' | 'criadoEm'>): Promise<string> {
  const refDoc = await addDoc(collection(db, 'pericias'), {
    ...data,
    criadoEm: serverTimestamp(),
  });
  return refDoc.id;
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
  texto: string,
  status: 'rascunho' | 'validado' = 'rascunho'
): Promise<void> {
  await updateDoc(doc(db, 'pericias', periciaId), {
    [`pareceres.${agente}`]: texto,
    [`pareceresStatus.${agente}`]: status,
  });
}

export async function salvarIFBrAPericia(
  periciaId: string,
  ifbra: Record<string, number>,
  total: number
): Promise<void> {
  await updateDoc(doc(db, 'pericias', periciaId), {
    ifbra,
    ifbraStatus: `IFBrA ${total} pts`,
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
  const refDoc = await addDoc(collection(db, 'documentos'), {
    ...data,
    criadoEm: serverTimestamp(),
  });
  return refDoc.id;
}
