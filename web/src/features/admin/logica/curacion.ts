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
  /** Sin tocar = no existe la clave; nombre = imagen subida; `null` = quitar la publicada. */
  imagen?: string | null;
}

export const TIPOS_IMAGEN = ['image/png', 'image/jpeg', 'image/webp'];
export const MAX_BYTES_IMAGEN = 2 * 1024 * 1024;

/** Mismas reglas que la API, para no subir un archivo que se rechazará. */
export function problemaDeImagen({ type, size }: { type: string; size: number }): string | null {
  if (!TIPOS_IMAGEN.includes(type)) return 'Solo se aceptan imágenes PNG, JPEG o WebP.';
  if (size === 0 || size > MAX_BYTES_IMAGEN) return 'La imagen debe pesar entre 1 byte y 2 MB.';
  return null;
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

export function aEntrada(
  pregunta: PreguntaExtraida,
  archivo: string,
  borrador: Borrador,
): EntradaCurada {
  return {
    codigo: pregunta.codigo,
    respuesta: borrador.respuesta,
    enunciado: borrador.enunciado.trim(),
    opciones: borrador.opciones.map((o) => o.trim()),
    tema: borrador.tema.trim() || pregunta.materia,
    explicacion: borrador.explicacion.trim() || explicacionPorDefecto(archivo),
    // Si no se toca la imagen, el campo no viaja y la API conserva la publicada.
    ...(borrador.imagen === undefined ? {} : { rutaImagen: borrador.imagen }),
  };
}


export interface EntradaCurada {
  codigo: string;
  respuesta: string;
  enunciado: string;
  opciones: string[];
  tema: string;
  explicacion: string;
  rutaImagen?: string | null;
}
