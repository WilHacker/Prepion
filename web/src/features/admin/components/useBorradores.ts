import { useState } from 'react';
import { borradorInicial, type Borrador, type PreguntaExtraida } from '../logica/curacion';

type Borradores = Record<string, Borrador>;

function leer(clave: string): Borradores {
  try {
    return JSON.parse(sessionStorage.getItem(clave) ?? '{}') as Borradores;
  } catch {
    return {};
  }
}

/** Lo curado sobrevive a recargas y a una sesión vencida mientras viva la pestaña. */
export function useBorradores(archivo: string) {
  const clave = `prepion.curacion.${archivo}`;
  const [borradores, setBorradores] = useState<Borradores>(() => leer(clave));

  function guardar(nuevos: Borradores) {
    setBorradores(nuevos);
    sessionStorage.setItem(clave, JSON.stringify(nuevos));
  }

  const borradorDe = (p: PreguntaExtraida) => borradores[p.codigo] ?? borradorInicial(p);

  return {
    borradorDe,
    cambiar: (p: PreguntaExtraida, cambios: Partial<Borrador>) =>
      guardar({ ...borradores, [p.codigo]: { ...borradorDe(p), ...cambios } }),
    descartar: (codigos: string[]) =>
      guardar(Object.fromEntries(Object.entries(borradores).filter(([c]) => !codigos.includes(c)))),
  };
}
