import { env } from '../../../shared/config/env';

const PASOS = [
  ['Instala la app', 'Descarga el APK en tu celular Android y permite su instalación.'],
  ['Elige tu meta', 'Indica cuántas preguntas quieres practicar al día y la fecha de tu examen.'],
  ['Practica a diario', 'Responde la práctica del día, también sin internet. Lo que falles volverá.'],
  ['Revisa tu progreso', 'Mira tu dominio por tema y refuerza con práctica libre.'],
] as const;

const BOTON = 'mt-6 inline-block rounded-xl bg-solar px-6 py-3.5 font-semibold text-canvas';

export function GuiaYDescarga() {
  return (
    <>
      <section id="guia" className="border-t border-white/10 py-14">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-2xl font-bold">Guía rápida</h2>
          <ol className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {PASOS.map(([titulo, texto], i) => (
              <li key={titulo} className="rounded-xl border border-white/10 bg-surface p-5">
                <p className="text-2xl font-extrabold text-solar">{i + 1}</p>
                <h3 className="mt-2 font-semibold">{titulo}</h3>
                <p className="mt-1 text-sm leading-relaxed text-muted">{texto}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="descarga" className="border-t border-white/10 py-14">
        <div className="mx-auto max-w-6xl px-6">
          <div className="rounded-2xl border border-white/10 bg-surface p-8">
            <h2 className="text-2xl font-bold">Descarga la app</h2>
            <p className="mt-3 max-w-2xl text-muted">
              Gratuita para Android y funciona sin internet.
            </p>
            {env.apkUrl ? (
              <a href={env.apkUrl} className={BOTON}>
                Descargar APK
              </a>
            ) : (
              <button type="button" disabled className={`${BOTON} cursor-not-allowed opacity-70`}>
                Descargar APK (Próximamente)
              </button>
            )}
          </div>
        </div>
      </section>
    </>
  );
}
