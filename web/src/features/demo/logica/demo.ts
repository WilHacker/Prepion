export const NOTA_MINIMA_APROBACION = 51;
export const LETRAS = ['A', 'B', 'C', 'D', 'E'] as const;

export interface PreguntaDemo {
  id: string;
  codigo: string;
  materia: string;
  enunciado: string;
  opciones: string[];
  respuesta: string;
  explicacion: string;
  rutaImagen: string | null;
  verificada: boolean;
}

export interface ResultadoDemo {
  correctas: number;
  total: number;
  /** Sobre 100, igual que el simulacro de la app. */
  puntaje: number;
  aprobado: boolean;
  porMateria: { materia: string; correctas: number; total: number }[];
}

/** Las preguntas sin responder cuentan como incorrectas. */
export function calificarDemo(
  preguntas: PreguntaDemo[],
  elegidas: Record<string, string | undefined>,
): ResultadoDemo {
  const porMateria = new Map<string, { materia: string; correctas: number; total: number }>();
  let correctas = 0;
  for (const p of preguntas) {
    const acierto = elegidas[p.id] === p.respuesta;
    if (acierto) correctas += 1;
    const fila = porMateria.get(p.materia) ?? { materia: p.materia, correctas: 0, total: 0 };
    fila.total += 1;
    if (acierto) fila.correctas += 1;
    porMateria.set(p.materia, fila);
  }
  const puntaje = preguntas.length === 0 ? 0 : Math.round((100 * correctas) / preguntas.length);
  return {
    correctas,
    total: preguntas.length,
    puntaje,
    aprobado: puntaje >= NOTA_MINIMA_APROBACION,
    porMateria: [...porMateria.values()],
  };
}

export const faltanPorResponder = (
  preguntas: PreguntaDemo[],
  elegidas: Record<string, string | undefined>,
) => preguntas.filter((p) => !elegidas[p.id]).length;
