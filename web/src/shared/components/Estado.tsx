import { mensajeDeError } from '../api/mensajeDeError';

interface Props {
  consulta: { isPending: boolean; isError: boolean; error: unknown; refetch: () => unknown };
  cargando: string;
}

/** Aviso de carga o de error (con reintento) de una consulta. */
export function Estado({ consulta, cargando }: Props) {
  if (consulta.isError) {
    return (
      <p role="alert" className="my-4 text-gold">
        {mensajeDeError(consulta.error)}{' '}
        <button type="button" onClick={() => void consulta.refetch()} className="font-semibold text-sky">
          Reintentar
        </button>
      </p>
    );
  }
  return consulta.isPending ? (
    <p role="status" className="my-4 text-muted">
      {cargando}
    </p>
  ) : null;
}
