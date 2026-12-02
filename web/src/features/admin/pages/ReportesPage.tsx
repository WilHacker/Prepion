import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { Estado } from '../../../shared/components/Estado';
import { cerrarReporte, listarReportes, type ReporteAdmin } from '../api/adminApi';
import { EditorPregunta } from '../components/EditorPregunta';
import { etiquetaMotivo, type EstadoReporte } from '../logica/revision';

const FECHA = new Intl.DateTimeFormat('es-BO', { dateStyle: 'medium', timeStyle: 'short' });
const PESTANAS: readonly { estado: EstadoReporte; etiqueta: string }[] = [
  { estado: 'pendiente', etiqueta: 'Pendientes' },
  { estado: 'resuelto', etiqueta: 'Resueltos' },
  { estado: 'descartado', etiqueta: 'Descartados' },
];

export function ReportesPage() {
  const [estado, setEstado] = useState<EstadoReporte>('pendiente');
  const reportes = useQuery({ queryKey: ['reportes', estado], queryFn: () => listarReportes(estado) });

  return (
    <>
      <h1 className="text-2xl font-bold">Reportes de estudiantes</h1>
      <div role="group" aria-label="Estado" className="mt-5 flex gap-2">
        {PESTANAS.map((p) => (
          <button
            key={p.estado}
            type="button"
            aria-pressed={estado === p.estado}
            onClick={() => setEstado(p.estado)}
            className={`rounded-full px-5 py-2 text-sm font-semibold ${
              estado === p.estado ? 'bg-solar text-canvas' : 'border border-white/10 bg-surface text-muted'
            }`}
          >
            {p.etiqueta}
          </button>
        ))}
      </div>
      <Estado consulta={reportes} cargando="Cargando los reportes…" />
      {reportes.data?.length === 0 && <p className="mt-6 text-muted">No hay reportes en este estado.</p>}
      <ul className="mt-6 space-y-4">
        {reportes.data?.map((r) => (
          <TarjetaReporte key={r.id} reporte={r} />
        ))}
      </ul>
    </>
  );
}

function TarjetaReporte({ reporte }: { reporte: ReporteAdmin }) {
  const clienteConsultas = useQueryClient();
  const [abierta, setAbierta] = useState(false);
  const [nota, setNota] = useState('');
  const cerrar = useMutation({
    mutationFn: (estado: 'resuelto' | 'descartado') => cerrarReporte(reporte.id, estado, nota),
    onSuccess: () => clienteConsultas.invalidateQueries({ queryKey: ['reportes'] }),
  });
  const pendiente = reporte.estado === 'pendiente';

  return (
    <li className="rounded-xl border border-white/10 bg-surface p-5">
      <p className="text-sm text-muted">
        {reporte.codigo ?? 'Pregunta fuera del banco'} · {FECHA.format(new Date(reporte.creadoEn))}
      </p>
      <p className="mt-1 font-semibold">{etiquetaMotivo(reporte.motivo)}</p>
      {reporte.comentario && <p className="mt-1 text-sm text-ink">“{reporte.comentario}”</p>}
      {reporte.enunciado && <p className="mt-2 text-sm text-muted">{reporte.enunciado}</p>}
      {!pendiente && reporte.nota && <p className="mt-2 text-sm text-sky">Nota: {reporte.nota}</p>}

      {pendiente && (
        <>
          <button
            type="button"
            onClick={() => setAbierta(!abierta)}
            className="mt-3 text-sm font-semibold text-sky"
          >
            {abierta ? 'Ocultar la pregunta' : 'Abrir y corregir la pregunta'}
          </button>
          {abierta && <EditorPregunta preguntaId={reporte.preguntaId} />}
          <label className="mt-4 block text-sm text-muted">
            Nota de cierre (opcional)
            <textarea
              value={nota}
              onChange={(e) => setNota(e.target.value)}
              rows={2}
              maxLength={1000}
              className="mt-1 w-full rounded-lg border border-white/10 bg-canvas px-3 py-2 text-sm text-ink focus:border-sky"
            />
          </label>
          <div className="mt-3 flex flex-wrap gap-3">
            <button
              type="button"
              disabled={cerrar.isPending}
              onClick={() => cerrar.mutate('resuelto')}
              className="rounded-xl bg-solar px-5 py-2 text-sm font-semibold text-canvas disabled:opacity-60"
            >
              Marcar como resuelto
            </button>
            <button
              type="button"
              disabled={cerrar.isPending}
              onClick={() => cerrar.mutate('descartado')}
              className="rounded-xl border border-white/10 px-5 py-2 text-sm font-semibold text-muted disabled:opacity-60"
            >
              Descartar
            </button>
          </div>
          {cerrar.isError && (
            <p role="alert" className="mt-2 text-sm text-gold">
              {mensajeDeError(cerrar.error)}
            </p>
          )}
        </>
      )}
    </li>
  );
}
