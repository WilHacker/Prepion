export const SIN_ANIO = 'Sin año';

/** Agrupa por el primer año que aparezca en el nombre del PDF o en su título. */
export function agruparPorAnio<T extends { archivo: string; titulo: string }>(
  examenes: readonly T[],
): [string, T[]][] {
  const grupos = new Map<string, T[]>();
  for (const examen of examenes) {
    const anio = /20\d{2}/.exec(`${examen.archivo} ${examen.titulo}`)?.[0] ?? SIN_ANIO;
    grupos.set(anio, [...(grupos.get(anio) ?? []), examen]);
  }
  const clave = (anio: string) => (anio === SIN_ANIO ? '' : anio);
  return [...grupos].sort(([a], [b]) => clave(b).localeCompare(clave(a)));
}

export interface ResultadoLote {
  descargados: number;
  errores: { archivo: string; motivo: string }[];
  cancelado: boolean;
}

interface OpcionesLote {
  descargar: (archivo: string) => Promise<unknown>;
  explicar: (error: unknown) => string;
  alAvanzar: (hechos: number) => void;
  cancelado: () => boolean;
}

/** Una petición por PDF: un error no detiene el lote y cancelar frena los que faltan. */
export async function descargarEnLote(
  archivos: readonly string[],
  { descargar, explicar, alAvanzar, cancelado }: OpcionesLote,
): Promise<ResultadoLote> {
  let descargados = 0;
  const errores: ResultadoLote['errores'] = [];
  for (const [indice, archivo] of archivos.entries()) {
    if (cancelado()) return { descargados, errores, cancelado: true };
    try {
      await descargar(archivo);
      descargados += 1;
    } catch (error) {
      errores.push({ archivo, motivo: explicar(error) });
    }
    alAvanzar(indice + 1);
  }
  return { descargados, errores, cancelado: false };
}
