import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { Estado } from '../../../shared/components/Estado';
import { aprobarRevision, revisionesPendientes } from '../api/adminApi';
import { etiquetaRevision, puedeAprobar, type PendienteRevision } from '../logica/revision';

export function RevisionesPage() {
  const pendientes = useQuery({ queryKey: ['revisiones'], queryFn: revisionesPendientes });

  return (
    <>
      <h1 className="text-2xl font-bold">Revisiones pendientes</h1>
      <p className="mt-2 max-w-3xl text-muted">
        Una pregunta se marca como <strong>verificada</strong> cuando dos personas distintas la
        aprueban. Si se corrige, las aprobaciones anteriores dejan de valer.
      </p>
      <Estado consulta={pendientes} cargando="Cargando las preguntas…" />
      {pendientes.data?.length === 0 && (
        <p className="mt-6 text-muted">Todas las preguntas del banco están verificadas.</p>
      )}
      <ul className="mt-6 space-y-4">
        {pendientes.data?.map((p) => (
          <TarjetaRevision key={p.pregunta.id} pendiente={p} />
        ))}
      </ul>
    </>
  );
}

function TarjetaRevision({ pendiente }: { pendiente: PendienteRevision }) {
  const clienteConsultas = useQueryClient();
  const { pregunta } = pendiente;
  const [comentario, setComentario] = useState('');
  const aprobar = useMutation({
    mutationFn: () => aprobarRevision(pregunta.id, comentario),
    onSuccess: () => clienteConsultas.invalidateQueries({ queryKey: ['revisiones'] }),
  });

  return (
    <li className="rounded-xl border border-white/10 bg-surface p-5">
      <p className="text-sm text-muted">{pregunta.codigo}</p>
      <p className="mt-1 font-semibold">{pregunta.enunciado}</p>
      <ol className="mt-3 space-y-1 text-sm">
        {pregunta.opciones.map((opcion, i) => (
          <li key={i} className={'ABCDE'[i] === pregunta.respuesta ? 'font-semibold text-sky' : 'text-muted'}>
            {'ABCDE'[i]}) {opcion}
            {'ABCDE'[i] === pregunta.respuesta && ' ✓ respuesta marcada'}
          </li>
        ))}
      </ol>
      <p className="mt-3 text-sm text-muted">{pregunta.explicacion}</p>
      <p className={`mt-3 text-sm ${pendiente.aprobadaPorMi ? 'text-gold' : 'text-muted'}`}>
        {etiquetaRevision(pendiente)}
      </p>
      <label className="mt-3 block text-sm text-muted">
        Comentario (opcional)
        <input
          value={comentario}
          onChange={(e) => setComentario(e.target.value)}
          maxLength={500}
          className="mt-1 w-full rounded-lg border border-white/10 bg-canvas px-3 py-2 text-sm text-ink focus:border-sky"
        />
      </label>
      <button
        type="button"
        disabled={!puedeAprobar(pendiente) || aprobar.isPending}
        onClick={() => aprobar.mutate()}
        className="mt-3 rounded-xl bg-solar px-5 py-2 text-sm font-semibold text-canvas disabled:cursor-not-allowed disabled:opacity-50"
      >
        {aprobar.isPending ? 'Guardando…' : 'La respuesta es correcta: aprobar'}
      </button>
      {aprobar.isError && (
        <p role="alert" className="mt-2 text-sm text-gold">
          {mensajeDeError(aprobar.error)}
        </p>
      )}
    </li>
  );
}
