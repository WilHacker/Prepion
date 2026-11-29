import { apiClient } from '../../../shared/api/apiClient';
import type { EntradaCurada, PreguntaExtraida } from '../logica/curacion';

// Recolectar y recalibrar tardan bastante más que una consulta normal.
const ESPERA_RECOLECCION_MS = 180_000;
const ESPERA_RECALIBRACION_MS = 120_000;

export interface Cuenta {
  id: string;
  correo: string | null;
  rol: string;
}

export interface Resumen {
  usuarios: number;
  respuestas: number;
  preguntasPublicadas: number;
  bancoVersion: number | null;
  paqueteVersion: number | null;
  paqueteOrigen: string | null;
  examenesDescargados: number;
}

export interface Recoleccion {
  encontrados: number;
  descargados: string[];
  pendientes: number;
  errores: { archivo: string; motivo: string }[];
}

export interface Recalibracion {
  version: number;
  origen: 'simulado' | 'real';
  usuarios: number;
  preguntas: number;
  temas: number;
}

export const esAdmin = (cuenta: Cuenta) => cuenta.rol === 'admin';

export async function iniciarSesion(correo: string, contrasena: string) {
  const { data } = await apiClient.post<{ token: string; cuenta: Cuenta }>('/auth/login', {
    correo,
    contrasena,
  });
  return data;
}

export async function obtenerCuenta() {
  return (await apiClient.get<Cuenta>('/auth/yo')).data;
}

export async function obtenerResumen() {
  return (await apiClient.get<Resumen>('/admin/resumen')).data;
}

export async function recolectarExamenes() {
  const { data } = await apiClient.post<Recoleccion>('/admin/examenes/recolectar', null, {
    timeout: ESPERA_RECOLECCION_MS,
  });
  return data;
}

export async function recalibrarConocimiento() {
  const { data } = await apiClient.post<Recalibracion>('/admin/conocimiento/recalibrar', null, {
    timeout: ESPERA_RECALIBRACION_MS,
  });
  return data;
}

// La primera lista y la extracción analizan PDF; la publicación vuelve a leerlo.
const ESPERA_ANALISIS_MS = 120_000;
const ESPERA_DESCARGA_MS = 60_000;

export type EstadoExamen = 'nuevo' | 'descargado' | 'con_error';

export interface ExamenCatalogo {
  archivo: string;
  titulo: string;
  estado: EstadoExamen;
  tamanoBytes: number | null;
  paginas: number;
  preguntas: number;
  conCincoOpciones: number;
  veredicto: string;
  motivo: string;
}

const rutaExamen = (archivo: string) => `/admin/examenes/${encodeURIComponent(archivo)}`;

export async function listarExamenes() {
  const { data } = await apiClient.get<ExamenCatalogo[]>('/admin/examenes', {
    params: { incluirPendientes: true },
    timeout: ESPERA_ANALISIS_MS,
  });
  return data;
}

export async function actualizarCatalogo() {
  // limite=0: registra lo que publica el portal sin descargar nada.
  const { data } = await apiClient.post<Recoleccion>('/admin/examenes/recolectar', null, {
    params: { limite: 0 },
    timeout: ESPERA_DESCARGA_MS,
  });
  return data;
}

export async function descargarExamen(archivo: string) {
  await apiClient.post(`${rutaExamen(archivo)}/descargar`, null, { timeout: ESPERA_DESCARGA_MS });
}

export async function obtenerPreguntas(archivo: string) {
  const { data } = await apiClient.get<PreguntaExtraida[]>(`${rutaExamen(archivo)}/preguntas`, {
    timeout: ESPERA_ANALISIS_MS,
  });
  return data;
}

export async function obtenerPdf(archivo: string) {
  // Como blob: un <iframe> apuntando a la API no enviaría el token.
  const { data } = await apiClient.get<Blob>(`${rutaExamen(archivo)}/pdf`, {
    responseType: 'blob',
    timeout: ESPERA_DESCARGA_MS,
  });
  return data;
}

export async function publicarPreguntas(archivo: string, preguntas: EntradaCurada[]) {
  const { data } = await apiClient.post<{ version: number; agregadas: number; totalBanco: number }>(
    `${rutaExamen(archivo)}/publicar`,
    { preguntas },
    { timeout: ESPERA_ANALISIS_MS },
  );
  return data;
}

export async function obtenerTemas() {
  const { data } = await apiClient.get<{ materia: string; temas: { nombre: string }[] }[]>('/temas');
  return data;
}
