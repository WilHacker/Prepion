import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { env } from '../../../shared/config/env';
import { Estado } from '../../../shared/components/Estado';
import { obtenerDemo, urlImagenDemo } from '../api/demoApi';
import {
  calificarDemo,
  faltanPorResponder,
  LETRAS,
  NOTA_MINIMA_APROBACION,
  type PreguntaDemo,
} from '../logica/demo';

export function DemoPage() {
  // Cada visita pide preguntas nuevas; no se reutiliza la caché al volver a intentar.
  const demo = useQuery({ queryKey: ['demo'], queryFn: obtenerDemo, staleTime: 0, gcTime: 0 });
  const [elegidas, setElegidas] = useState<Record<string, string | undefined>>({});
  const [entregado, setEntregado] = useState(false);
  const preguntas = demo.data?.preguntas ?? [];

  function reiniciar() {
    setElegidas({});
    setEntregado(false);
    void demo.refetch();
  }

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
        <h1 className="text-3xl font-extrabold">Mini-simulacro de 5 preguntas</h1>
        <p className="mt-2 text-muted">
          Preguntas reales de exámenes de la FCyT. Sin registro, sin instalar nada: responde, mira
          tu nota sobre 100 y lee la explicación de cada una.
        </p>

        <Estado consulta={demo} cargando="Preparando tus preguntas…" />
        {demo.isFetching && !demo.isPending && <p className="mt-4 text-muted">Cargando…</p>}

        {!demo.isFetching && preguntas.length === 0 && demo.isSuccess && (
          <p className="mt-6 text-muted">Todavía no hay preguntas disponibles para la prueba.</p>
        )}

        {!demo.isFetching && preguntas.length > 0 && !entregado && (
          <Cuestionario
            preguntas={preguntas}
            elegidas={elegidas}
            alElegir={(id, letra) => setElegidas({ ...elegidas, [id]: letra })}
            alEntregar={() => setEntregado(true)}
          />
        )}

        {!demo.isFetching && preguntas.length > 0 && entregado && (
          <Resultado preguntas={preguntas} elegidas={elegidas} alReintentar={reiniciar} />
        )}
      </main>
    </div>
  );
}

function Cuestionario(props: {
  preguntas: PreguntaDemo[];
  elegidas: Record<string, string | undefined>;
  alElegir: (id: string, letra: string) => void;
  alEntregar: () => void;
}) {
  const { preguntas, elegidas, alElegir, alEntregar } = props;
  const faltan = faltanPorResponder(preguntas, elegidas);

  return (
    <form
      className="mt-8 space-y-6"
      onSubmit={(e) => {
        e.preventDefault();
        alEntregar();
      }}
    >
      {preguntas.map((p, i) => (
        <fieldset key={p.id} className="rounded-xl border border-white/10 bg-surface p-5">
          <legend className="px-2 text-sm font-semibold text-sky">
            {i + 1} de {preguntas.length} · {p.materia}
          </legend>
          <Enunciado pregunta={p} />
          <div role="radiogroup" aria-label={`Opciones de la pregunta ${i + 1}`} className="mt-4 space-y-2">
            {p.opciones.map((opcion, j) => (
              <label
                key={LETRAS[j]}
                className={`flex cursor-pointer items-start gap-3 rounded-lg border px-4 py-3 text-sm ${
                  elegidas[p.id] === LETRAS[j]
                    ? 'border-solar bg-canvas'
                    : 'border-white/10 hover:border-sky'
                }`}
              >
                <input
                  type="radio"
                  name={`pregunta-${p.id}`}
                  checked={elegidas[p.id] === LETRAS[j]}
                  onChange={() => alElegir(p.id, LETRAS[j])}
                  className="mt-0.5 size-4 accent-[#F86624]"
                />
                <span>
                  <strong>{LETRAS[j]})</strong> {opcion}
                </span>
              </label>
            ))}
          </div>
        </fieldset>
      ))}
      <div>
        <button
          type="submit"
          className="rounded-xl bg-solar px-6 py-3.5 font-semibold text-canvas"
        >
          Ver mi resultado
        </button>
        {faltan > 0 && (
          <p role="status" className="mt-2 text-sm text-gold">
            {faltan === 1 ? 'Te falta 1 pregunta' : `Te faltan ${faltan} preguntas`}: las que dejes
            en blanco cuentan como incorrectas.
          </p>
        )}
      </div>
    </form>
  );
}

function Enunciado({ pregunta }: { pregunta: PreguntaDemo }) {
  return (
    <>
      <p className="mt-2 font-semibold">{pregunta.enunciado}</p>
      {pregunta.rutaImagen && (
        <img
          src={urlImagenDemo(pregunta.rutaImagen)}
          alt={`Figura de la pregunta ${pregunta.codigo}`}
          className="mt-3 max-h-64 rounded-lg bg-white object-contain"
        />
      )}
    </>
  );
}

function Resultado(props: {
  preguntas: PreguntaDemo[];
  elegidas: Record<string, string | undefined>;
  alReintentar: () => void;
}) {
  const { preguntas, elegidas, alReintentar } = props;
  const resultado = calificarDemo(preguntas, elegidas);

  return (
    <section aria-labelledby="titulo-resultado" className="mt-8">
      <div className="rounded-2xl border border-white/10 bg-surface p-6 text-center">
        <h2 id="titulo-resultado" className="text-sm font-semibold tracking-wide text-muted uppercase">
          Tu nota
        </h2>
        <p className="mt-2 text-6xl font-extrabold text-glow">
          {resultado.puntaje}
          <span className="text-2xl text-muted"> / 100</span>
        </p>
        <p className={`mt-2 text-lg font-semibold ${resultado.aprobado ? 'text-sky' : 'text-gold'}`}>
          {resultado.aprobado
            ? `Aprobado (mínimo ${NOTA_MINIMA_APROBACION})`
            : 'Aún por reforzar'}
        </p>
        <p className="mt-1 text-sm text-muted">
          {resultado.correctas} de {resultado.total} correctas
        </p>
      </div>

      <ul className="mt-6 space-y-4">
        {preguntas.map((p, i) => {
          const elegida = elegidas[p.id];
          const acierto = elegida === p.respuesta;
          return (
            <li key={p.id} className="rounded-xl border border-white/10 bg-surface p-5">
              <p className={`text-sm font-semibold ${acierto ? 'text-sky' : 'text-gold'}`}>
                {i + 1}. {p.materia} · {acierto ? 'Correcta' : elegida ? 'Incorrecta' : 'Sin responder'}
              </p>
              <Enunciado pregunta={p} />
              <p className="mt-3 text-sm">
                Tu respuesta: <strong>{elegida ?? '—'}</strong> · Correcta: <strong>{p.respuesta}</strong>
              </p>
              <p className="mt-2 text-sm text-muted">{p.explicacion}</p>
            </li>
          );
        })}
      </ul>

      <div className="mt-8 rounded-2xl border border-white/10 bg-surface p-6">
        <h2 className="text-xl font-bold">Sigue practicando con la app</h2>
        <p className="mt-2 text-muted">
          En la app tienes simulacros cronometrados completos, repaso espaciado que repite lo que
          fallas y tu avance real, todo sin internet.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          {env.apkUrl ? (
            <a href={env.apkUrl} className="rounded-xl bg-solar px-6 py-3 font-semibold text-canvas">
              Descargar APK
            </a>
          ) : (
            <Link to="/#descarga" className="rounded-xl bg-solar px-6 py-3 font-semibold text-canvas">
              Descargar la app
            </Link>
          )}
          <button
            type="button"
            onClick={alReintentar}
            className="rounded-xl border-[1.5px] border-sky px-6 py-3 font-semibold text-sky"
          >
            Probar con otras 5 preguntas
          </button>
        </div>
      </div>
    </section>
  );
}
