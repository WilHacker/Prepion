import { useQuery } from '@tanstack/react-query';
import { Estado } from '../../../shared/components/Estado';
import { obtenerResumenPublico } from '../api/resumenPublico';

const FECHA = new Intl.DateTimeFormat('es-BO', { dateStyle: 'long' });

export function MetricasBanco() {
  const resumen = useQuery({ queryKey: ['resumen-publico'], queryFn: obtenerResumenPublico });
  const datos = resumen.data;

  return (
    <section aria-labelledby="titulo-banco" className="border-t border-white/10 py-14">
      <div className="mx-auto max-w-6xl px-6">
        <h2 id="titulo-banco" className="text-2xl font-bold">
          El banco de preguntas hoy
        </h2>
        <Estado consulta={resumen} cargando="Consultando el banco…" />
        {datos && datos.bancoVersion === null && (
          <p className="mt-4 text-muted">Todavía no hay un banco publicado.</p>
        )}
        {datos && datos.bancoVersion !== null && (
          <dl className="mt-6 grid gap-4 sm:grid-cols-3">
            {[
              ['Preguntas publicadas', datos.preguntasPublicadas],
              ['Versión del banco', datos.bancoVersion],
              [
                'Última actualización',
                datos.ultimaActualizacion
                  ? FECHA.format(new Date(datos.ultimaActualizacion))
                  : '—',
              ],
            ].map(([etiqueta, valor]) => (
              <div key={etiqueta} className="rounded-xl border border-white/10 bg-surface p-5">
                <dt className="text-sm text-muted">{etiqueta}</dt>
                <dd className="mt-1 text-2xl font-bold text-glow">{valor}</dd>
              </div>
            ))}
          </dl>
        )}
      </div>
    </section>
  );
}
