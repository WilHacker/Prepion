import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Estado } from '../../../shared/components/Estado';
import { obtenerRankingPublico, type Periodo } from '../api/rankingApi';

const PERIODOS: readonly { valor: Periodo; etiqueta: string }[] = [
  { valor: 'semanal', etiqueta: 'Semanal' },
  { valor: 'general', etiqueta: 'General' },
];

const FECHA = new Intl.DateTimeFormat('es-BO', { dateStyle: 'long', timeStyle: 'short' });

export function RankingPage() {
  const [periodo, setPeriodo] = useState<Periodo>('semanal');
  const ranking = useQuery({
    queryKey: ['ranking-publico', periodo],
    queryFn: () => obtenerRankingPublico(periodo),
  });

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="border-b border-white/10">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3">
            <img src="/logo_prepion.png" alt="Logo de Prepion" className="h-9 w-auto" />
            <span className="text-lg font-bold">Prepion</span>
          </Link>
          <Link to="/" className="text-sm font-semibold text-sky">
            ← Inicio
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-6 py-10">
        <h1 className="text-3xl font-extrabold">Ranking de postulantes</h1>
        <p className="mt-2 text-muted">
          Los 10 mejores de la comunidad. Solo se muestran alias y cifras: nunca correos ni datos
          personales. Gana quien combina aciertos, precisión y constancia, no quien más responde.
        </p>

        <div role="group" aria-label="Periodo" className="mt-6 flex gap-2">
          {PERIODOS.map(({ valor, etiqueta }) => (
            <button
              key={valor}
              type="button"
              aria-pressed={periodo === valor}
              onClick={() => setPeriodo(valor)}
              className={`rounded-full px-5 py-2 text-sm font-semibold ${
                periodo === valor
                  ? 'bg-solar text-canvas'
                  : 'border border-white/10 bg-surface text-muted'
              }`}
            >
              {etiqueta}
            </button>
          ))}
        </div>

        <Estado consulta={ranking} cargando="Cargando el ranking…" />
        {ranking.data?.top.length === 0 && (
          <p className="mt-6 text-muted">Todavía nadie sumó puntos en este periodo.</p>
        )}
        {ranking.data && ranking.data.top.length > 0 && (
          <>
            <ol className="mt-6 space-y-3">
              {ranking.data.top.map((fila) => (
                <li
                  key={fila.posicion}
                  className="flex items-center gap-4 rounded-xl border border-white/10 bg-surface p-4"
                >
                  <span
                    className={`w-8 text-center text-xl font-extrabold ${
                      fila.posicion === 1 ? 'text-gold' : 'text-muted'
                    }`}
                  >
                    {fila.posicion}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-semibold">{fila.alias}</p>
                    <p className="text-sm text-muted">
                      {fila.precisionPorcentaje} % de precisión · {fila.totalRespondidas} respondidas
                      {fila.rachaDias > 0 && ` · racha de ${fila.rachaDias} d`}
                    </p>
                  </div>
                  <span className="text-2xl font-bold text-glow">{fila.puntaje}</span>
                </li>
              ))}
            </ol>
            <p className="mt-4 text-sm text-muted">
              {ranking.data.totalParticipantes} participantes · actualizado el{' '}
              {FECHA.format(new Date(ranking.data.generadoEn))}
            </p>
          </>
        )}
      </main>
    </div>
  );
}
