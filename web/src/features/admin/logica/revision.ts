import { LETRAS, problemaDe } from './curacion.ts';

export type EstadoReporte = 'pendiente' | 'resuelto' | 'descartado';

export interface PreguntaAdmin {
  id: string;
  codigo: string;
  enunciado: string;
  opciones: string[];
  respuesta: string;
  explicacion: string;
  rutaImagen: string | null;
  verificada: boolean;
}

/** Lo que se edita de una pregunta publicada (siempre cinco casillas de opción). */
export interface EdicionPregunta {
  enunciado: string;
  opciones: string[];
  respuesta: string;
  explicacion: string;
}

export const MOTIVOS: Record<string, string> = {
  respuesta_incorrecta: 'La respuesta es incorrecta',
  imagen_borrosa: 'La imagen se ve borrosa',
  error_tipografico: 'Error tipográfico',
  otro: 'Otro motivo',
};

export const etiquetaMotivo = (motivo: string) => MOTIVOS[motivo] ?? motivo;

export function edicionDe(pregunta: PreguntaAdmin): EdicionPregunta {
  return {
    enunciado: pregunta.enunciado,
    opciones: LETRAS.map((_, i) => pregunta.opciones[i] ?? ''),
    respuesta: pregunta.respuesta,
    explicacion: pregunta.explicacion,
  };
}

/** Mismas reglas que la API, para avisar antes de enviar. */
export function problemaDeEdicion(edicion: EdicionPregunta): string | null {
  if (!edicion.explicacion.trim()) return 'Falta la explicación.';
  return problemaDe({ ...edicion, tema: '' });
}

/** Solo viaja lo que cambió; sin cambios devuelve `null` (no hay nada que guardar). */
export function cambiosDe(original: PreguntaAdmin, editado: EdicionPregunta) {
  const base = edicionDe(original);
  const limpias = (o: string[]) => {
    const recortadas = o.map((t) => t.trim());
    while (recortadas.length > 0 && !recortadas[recortadas.length - 1]) recortadas.pop();
    return recortadas;
  };
  const cambios: Partial<EdicionPregunta> = {};
  if (editado.enunciado.trim() !== base.enunciado.trim()) cambios.enunciado = editado.enunciado.trim();
  if (editado.respuesta !== base.respuesta) cambios.respuesta = editado.respuesta;
  if (editado.explicacion.trim() !== base.explicacion.trim()) {
    cambios.explicacion = editado.explicacion.trim();
  }
  if (limpias(editado.opciones).join('\u0000') !== limpias(base.opciones).join('\u0000')) {
    cambios.opciones = limpias(editado.opciones);
  }
  return Object.keys(cambios).length === 0 ? null : cambios;
}

export interface PendienteRevision {
  pregunta: PreguntaAdmin;
  aprobaciones: number;
  aprobadaPorMi: boolean;
}

/** Quien ya aprobó no puede aprobar de nuevo: la segunda revisión es de otra persona. */
export const puedeAprobar = (pendiente: PendienteRevision) => !pendiente.aprobadaPorMi;

export function etiquetaRevision({ aprobaciones, aprobadaPorMi }: PendienteRevision): string {
  if (aprobadaPorMi) return 'Ya la aprobaste: falta la segunda revisión de otra persona';
  if (aprobaciones === 0) return 'Sin revisar';
  return `${aprobaciones} de 2 aprobaciones: falta tu revisión`;
}
