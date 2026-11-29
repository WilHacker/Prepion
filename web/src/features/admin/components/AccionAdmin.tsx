import { useMutation, useQueryClient } from '@tanstack/react-query';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';

interface Props<T> {
  titulo: string;
  descripcion: string;
  boton: string;
  confirmacion: string;
  ejecutar: () => Promise<T>;
  resumir: (resultado: T) => string;
}

/** Tarea del servidor: pide confirmación, muestra el avance y el resultado. */
export function AccionAdmin<T>(props: Props<T>) {
  const clienteConsultas = useQueryClient();
  const accion = useMutation({
    mutationFn: props.ejecutar,
    // Aunque falle, el servidor pudo cambiar algo: se vuelve a pedir el resumen.
    onSettled: () => clienteConsultas.invalidateQueries({ queryKey: ['resumen'] }),
  });

  return (
    <article className="rounded-xl border border-white/10 bg-surface p-6">
      <h3 className="text-lg font-semibold">{props.titulo}</h3>
      <p className="mt-2 text-sm leading-relaxed text-muted">{props.descripcion}</p>
      <button
        type="button"
        disabled={accion.isPending}
        onClick={() => window.confirm(props.confirmacion) && accion.mutate()}
        className="mt-5 rounded-xl bg-solar px-5 py-2.5 text-sm font-semibold text-canvas disabled:cursor-wait disabled:opacity-70"
      >
        {accion.isPending ? 'Procesando…' : props.boton}
      </button>
      <p role="status" className="mt-4 text-sm text-sky empty:mt-0">
        {accion.isSuccess && props.resumir(accion.data)}
      </p>
      {accion.isError && (
        <p role="alert" className="text-sm text-gold">
          {mensajeDeError(accion.error)}
        </p>
      )}
    </article>
  );
}
