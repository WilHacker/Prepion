export const LETRAS = ['A', 'B', 'C', 'D', 'E'] as const;

export interface PreguntaExtraida {
  codigo: string;
  materia: string;
  enunciado: string;
  opciones: string[];
  requiereImagen: boolean;
}

export interface Borrador {
  enunciado: string;
  opciones: string[];
  /** Vacía = la pregunta no se publica. Nunca viene marcada de antemano. */
  respuesta: string;
  tema: string;
  explicacion: string;
}

export function borradorInicial(pregunta: PreguntaExtraida): Borrador {
  return {
    enunciado: pregunta.enunciado,
    opciones: LETRAS.map((_, i) => pregunta.opciones[i] ?? ''),
    respuesta: '',
    tema: '',
    explicacion: '',
  };
}

export const explicacionPorDefecto = (archivo: string) =>
  `Revisada desde el examen oficial ${archivo}.`;

/** Mismas reglas que la API, para avisar antes de enviar todo el lote. */
export function problemaDe({ enunciado, opciones, respuesta }: Borrador): string | null {
  const limpias = opciones.map((o) => o.trim());
  while (limpias.length > 0 && !limpias[limpias.length - 1]) limpias.pop();
  if (!enunciado.trim()) return 'Falta el enunciado.';
  if (limpias.length < 2) return 'Necesita al menos 2 opciones.';
  if (limpias.includes('')) return 'Hay una opción vacía entre otras con texto.';
  if (!respuesta) return 'Marca la respuesta correcta.';
  if (LETRAS.findIndex((l) => l === respuesta) >= limpias.length) {
    return `La respuesta apunta a la opción ${respuesta}, que está vacía.`;
  }
  return null;
}

export function aEntrada(pregunta: PreguntaExtraida, archivo: string, borrador: Borrador) {
  return {
    codigo: pregunta.codigo,
    respuesta: borrador.respuesta,
    enunciado: borrador.enunciado.trim(),
    opciones: borrador.opciones.map((o) => o.trim()),
    tema: borrador.tema.trim() || pregunta.materia,
    explicacion: borrador.explicacion.trim() || explicacionPorDefecto(archivo),
  };
}

export type EntradaCurada = ReturnType<typeof aEntrada>;
