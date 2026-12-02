import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { Estado } from '../../../shared/components/Estado';
import { corregirPregunta, obtenerPregunta } from '../api/adminApi';
import { LETRAS } from '../logica/curacion';
import { cambiosDe, edicionDe, problemaDeEdicion, type EdicionPregunta } from '../logica/revision';

const CAMPO =
  'w-full rounded-lg border border-white/10 bg-canvas px-3 py-2 text-sm text-ink focus:border-sky';

/** Edita una pregunta ya publicada; al guardar, el servidor publica una versión nueva del banco. */
export function EditorPregunta({ preguntaId }: { preguntaId: string }) {
  const clienteConsultas = useQueryClient();
  const pregunta = useQuery({
    queryKey: ['pregunta', preguntaId],
    queryFn: () => obtenerPregunta(preguntaId),
  });
  const [edicion, setEdicion] = useState<EdicionPregunta>();
  const original = pregunta.data;

  useEffect(() => {
    if (original) setEdicion(edicionDe(original));
  }, [original]);

  const guardar = useMutation({
    mutationFn: (cambios: NonNullable<ReturnType<typeof cambiosDe>>) =>
      corregirPregunta(preguntaId, cambios),
    onSuccess: () => {
      void clienteConsultas.invalidateQueries({ queryKey: ['pregunta', preguntaId] });
      void clienteConsultas.invalidateQueries({ queryKey: ['revisiones'] });
    },
  });

  if (!original || !edicion) {
    return <Estado consulta={pregunta} cargando="Cargando la pregunta…" />;
  }
  const cambios = cambiosDe(original, edicion);
  const problema = problemaDeEdicion(edicion);
  const cambiar = (parte: Partial<EdicionPregunta>) => setEdicion({ ...edicion, ...parte });

  return (
    <div className="mt-4 space-y-3 rounded-xl border border-white/10 bg-canvas p-4">
      <p className="text-sm text-muted">
        {original.codigo} · {original.verificada ? 'Verificada (se anulará al corregir)' : 'Sin verificar'}
      </p>
      <label className="block text-sm text-muted">
        Enunciado
        <textarea
          value={edicion.enunciado}
          onChange={(e) => cambiar({ enunciado: e.target.value })}
          rows={3}
          maxLength={4000}
          className={`${CAMPO} mt-1`}
        />
      </label>
      {LETRAS.map((letra, i) => (
        <div key={letra} className="flex items-center gap-2">
          <label className="flex items-center gap-1.5 text-sm font-semibold">
            <input
              type="radio"
              name={`respuesta-${preguntaId}`}
              aria-label={`La respuesta es ${letra}`}
              checked={edicion.respuesta === letra}
              onChange={() => cambiar({ respuesta: letra })}
              className="size-4 accent-[#F86624]"
            />
            {letra}
          </label>
          <input
            aria-label={`Texto de la opción ${letra}`}
            value={edicion.opciones[i]}
            onChange={(e) =>
              cambiar({ opciones: edicion.opciones.map((o, j) => (j === i ? e.target.value : o)) })
            }
            maxLength={500}
            className={CAMPO}
          />
        </div>
      ))}
      <label className="block text-sm text-muted">
        Explicación
        <textarea
          value={edicion.explicacion}
          onChange={(e) => cambiar({ explicacion: e.target.value })}
          rows={2}
          maxLength={500}
          className={`${CAMPO} mt-1`}
        />
      </label>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={guardar.isPending || cambios === null || problema !== null}
          onClick={() => cambios && guardar.mutate(cambios)}
          className="rounded-xl bg-solar px-5 py-2 text-sm font-semibold text-canvas disabled:cursor-not-allowed disabled:opacity-50"
        >
          {guardar.isPending ? 'Publicando…' : 'Guardar corrección'}
        </button>
        {problema && <span className="text-sm text-gold">{problema}</span>}
        {!problema && cambios === null && <span className="text-sm text-muted">Sin cambios.</span>}
      </div>
      <p role="status" className="text-sm text-sky empty:hidden">
        {guardar.isSuccess && `Corrección publicada en el banco v${guardar.data.version}.`}
      </p>
      {guardar.isError && (
        <p role="alert" className="text-sm text-gold">
          {mensajeDeError(guardar.error)}
        </p>
      )}
    </div>
  );
}
