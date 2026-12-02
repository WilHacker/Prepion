import { Link } from 'react-router-dom';
import { env } from '../../../shared/config/env';
import { Ilustracion, type TipoIlustracion } from '../components/Ilustracion';
import {
  PASOS_INSTALACION,
  PREGUNTAS_FRECUENTES,
  RUTINA_DIARIA,
  SIN_INTERNET,
  type Paso,
} from '../logica/contenido';

const BOTON = 'inline-block rounded-xl bg-solar px-6 py-3.5 font-semibold text-canvas';

function Seccion(props: { id: string; titulo: string; intro?: string; children: React.ReactNode }) {
  return (
    <section id={props.id} aria-labelledby={`${props.id}-titulo`} className="border-t border-white/10 py-12">
      <h2 id={`${props.id}-titulo`} className="text-2xl font-bold">
        {props.titulo}
      </h2>
      {props.intro && <p className="mt-2 max-w-2xl text-muted">{props.intro}</p>}
      <div className="mt-6">{props.children}</div>
    </section>
  );
}

function ListaDePasos(props: { pasos: readonly Paso[]; color: string }) {
  return (
    <ol className="grid gap-4 sm:grid-cols-2">
      {props.pasos.map((paso, i) => (
        <li key={paso.titulo} className="rounded-xl border border-white/10 bg-surface p-5">
          <p className="text-2xl font-extrabold" style={{ color: props.color }}>
            {i + 1}
          </p>
          <h3 className="mt-1 font-semibold">{paso.titulo}</h3>
          <p className="mt-1 text-sm leading-relaxed text-muted">{paso.texto}</p>
        </li>
      ))}
    </ol>
  );
}

function Boton() {
  return env.apkUrl ? (
    <a href={env.apkUrl} className={BOTON}>
      Descargar APK
    </a>
  ) : (
    <button type="button" disabled className={`${BOTON} cursor-not-allowed opacity-70`}>
      Descargar APK (Próximamente)
    </button>
  );
}

const ENCABEZADOS: { tipo: TipoIlustracion; color: string; etiqueta: string }[] = [
  { tipo: 'descarga', color: '#F86624', etiqueta: 'Instalar' },
  { tipo: 'calendario', color: '#2D9CDB', etiqueta: '15 minutos al día' },
  { tipo: 'sin-conexion', color: '#F9C80E', etiqueta: 'Sin internet' },
  { tipo: 'escudo', color: '#FFF275', etiqueta: 'Preguntas frecuentes' },
];

export function GuiaPage() {
  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="border-b border-white/10">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3">
            <img src="/logo_prepion.png" alt="Logo de Prepion" className="h-9 w-auto" />
            <span className="text-lg font-bold">Prepion</span>
          </Link>
          <Link to="/" className="py-3 text-sm font-semibold text-sky">
            ← Inicio
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-6 py-10">
        <h1 className="text-3xl font-extrabold md:text-4xl">Guía de uso de Prepion</h1>
        <p className="mt-3 max-w-2xl text-lg text-muted">
          Todo lo que necesitas para instalar la app, estudiar 15 minutos al día y aprovecharla aunque no
          tengas internet.
        </p>

        <nav aria-label="Secciones de la guía" className="mt-6 flex flex-wrap gap-3">
          {[
            ['instalar', 'Instalar'],
            ['estudiar', 'Estudiar 15 min al día'],
            ['sin-internet', 'Sin internet'],
            ['preguntas', 'Preguntas frecuentes'],
          ].map(([id, texto]) => (
            <a
              key={id}
              href={`#${id}`}
              className="rounded-full border border-white/10 bg-surface px-4 py-2.5 text-sm font-semibold text-muted hover:text-glow"
            >
              {texto}
            </a>
          ))}
        </nav>

        <Seccion id="instalar" titulo="Cómo instalar la app" intro="Es un archivo APK para Android. Tarda menos de dos minutos.">
          <div className="mb-6 flex items-center gap-4">
            <Ilustracion tipo={ENCABEZADOS[0].tipo} color={ENCABEZADOS[0].color} />
            <Boton />
          </div>
          <ListaDePasos pasos={PASOS_INSTALACION} color="#F86624" />
        </Seccion>

        <Seccion
          id="estudiar"
          titulo="Cómo estudiar 15 minutos al día"
          intro="Poco y todos los días rinde más que mucho un solo día. Una rutina que funciona:"
        >
          <div className="mb-6">
            <Ilustracion tipo={ENCABEZADOS[1].tipo} color={ENCABEZADOS[1].color} />
          </div>
          <ListaDePasos pasos={RUTINA_DIARIA} color="#2D9CDB" />
        </Seccion>

        <Seccion id="sin-internet" titulo="Cómo funciona sin internet" intro="Prepion guarda todo en tu celular.">
          <div className="flex flex-col gap-5 sm:flex-row">
            <Ilustracion tipo={ENCABEZADOS[2].tipo} color={ENCABEZADOS[2].color} />
            <ul className="space-y-3 text-muted">
              {SIN_INTERNET.map((linea) => (
                <li key={linea} className="flex gap-3">
                  <span aria-hidden="true" className="text-gold">
                    •
                  </span>
                  <span>{linea}</span>
                </li>
              ))}
            </ul>
          </div>
        </Seccion>

        <Seccion id="preguntas" titulo="Preguntas frecuentes">
          <div className="mb-4">
            <Ilustracion tipo={ENCABEZADOS[3].tipo} color={ENCABEZADOS[3].color} />
          </div>
          <div className="space-y-3">
            {PREGUNTAS_FRECUENTES.map((p) => (
              <details key={p.pregunta} className="group rounded-xl border border-white/10 bg-surface p-5">
                <summary className="cursor-pointer list-none font-semibold marker:hidden">
                  <span className="flex items-center justify-between gap-4">
                    {p.pregunta}
                    <span aria-hidden="true" className="text-sky transition-transform group-open:rotate-45">
                      +
                    </span>
                  </span>
                </summary>
                <p className="mt-3 leading-relaxed text-muted">{p.respuesta}</p>
              </details>
            ))}
          </div>
        </Seccion>

        <section className="border-t border-white/10 py-12">
          <div className="rounded-2xl border border-white/10 bg-surface p-8">
            <h2 className="text-2xl font-bold">¿Listo para empezar?</h2>
            <p className="mt-2 text-muted">Descarga la app o prueba antes un mini-simulacro de 5 preguntas.</p>
            <div className="mt-5 flex flex-wrap items-center gap-4">
              <Boton />
              <Link
                to="/demo"
                className="rounded-xl border-[1.5px] border-gold px-6 py-3 font-semibold text-gold hover:text-glow"
              >
                Probar el mini-simulacro
              </Link>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
