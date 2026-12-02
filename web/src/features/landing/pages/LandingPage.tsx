import { Link } from 'react-router-dom';
import { GuiaYDescarga } from '../components/GuiaYDescarga';
import { MetricasBanco } from '../components/MetricasBanco';

interface Pilar {
  etiqueta: string;
  titulo: string;
  descripcion: string;
  acentoBorde: string;
  acentoEtiqueta: string;
}

const PILARES: readonly Pilar[] = [
  {
    etiqueta: 'FSRS · REPASO ESPACIADO',
    titulo: 'Repite justo antes de olvidar',
    descripcion:
      'Cada pregunta se programa según tu desempeño real para que inviertas tu tiempo en los temas que más te cuestan.',
    acentoBorde: 'border-t-[#F86624]',
    acentoEtiqueta: 'text-[#F86624]',
  },
  {
    etiqueta: 'BKT · DOMINIO POR TEMA',
    titulo: 'Mide tu nivel de preparación',
    descripcion:
      'Estima tu dominio por materia y tema en tiempo real, directo en tu teléfono y sin depender de conexión a internet.',
    acentoBorde: 'border-t-[#2D9CDB]',
    acentoEtiqueta: 'text-[#2D9CDB]',
  },
  {
    etiqueta: 'IRT · EXÁMENES REALES',
    titulo: 'Preguntas calibradas de la FCyT',
    descripcion:
      'Banco construido a partir de exámenes oficiales de admisión de la UMSS, ordenados de menor a mayor dificultad.',
    acentoBorde: 'border-t-[#F9C80E]',
    acentoEtiqueta: 'text-[#F9C80E]',
  },
];

export function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col bg-[#0B1320] text-[#F8FAFC]">
      <header className="sticky top-0 z-10 border-b border-white/10 bg-[#0B1320]/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3 py-1">
            <img
              src="/logo_prepion.png"
              alt="Logo de Prepion"
              className="h-9 w-auto object-contain"
            />
            <span className="text-lg font-bold tracking-tight text-[#F8FAFC]">Prepion</span>
          </Link>

          <nav aria-label="Navegación principal" className="hidden items-center gap-7 md:flex">
            <a
              href="#modelo"
              className="text-sm font-medium text-[#A3B1C6] transition-colors hover:text-[#FFF275]"
            >
              Modelo adaptativo
            </a>
            <a href="#guia" className="text-sm font-medium text-[#A3B1C6] transition-colors hover:text-[#FFF275]">
              Guía rápida
            </a>
            <Link
              to="/guia"
              className="text-sm font-medium text-[#A3B1C6] transition-colors hover:text-[#FFF275]"
            >
              Guía completa
            </Link>
            <Link
              to="/ranking"
              className="text-sm font-medium text-[#A3B1C6] transition-colors hover:text-[#FFF275]"
            >
              Ranking
            </Link>
            <a
              href="#descarga"
              className="text-sm font-medium text-[#A3B1C6] transition-colors hover:text-[#FFF275]"
            >
              Descarga
            </a>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <section className="mx-auto max-w-6xl px-6 py-20 md:py-28">
          <div className="max-w-3xl">
            <p className="mb-4 text-xs font-semibold tracking-[0.08em] text-[#FFF275] uppercase">
              App móvil gratuita · Offline-first · FCyT — UMSS
            </p>
            <h1 className="text-3xl leading-[1.15] font-extrabold tracking-[-0.02em] text-[#F8FAFC] md:text-5xl">
              Prepárate para el ingreso a la <span className="text-[#FFF275]">FCyT</span> con
              preguntas de exámenes reales.
            </h1>
            <p className="mt-6 text-lg leading-relaxed text-[#A3B1C6]">
              Practica todos los días sin internet, refuerza lo que fallas con repaso espaciado y
              conoce tu avance real antes del examen de admisión.
            </p>

            <div className="mt-9 flex flex-wrap items-center gap-4">
              <a
                href="#descarga"
                className="rounded-xl bg-[#F86624] px-6 py-3.5 text-[15px] font-semibold text-[#0B1320] transition-shadow hover:shadow-[0_0_16px_rgba(248,102,36,0.4)]"
              >
                Descargar la app
              </a>
              <Link
                to="/demo"
                className="rounded-xl border-[1.5px] border-[#F9C80E] px-6 py-3.5 text-[15px] font-semibold text-[#F9C80E] transition-colors hover:border-[#FFF275] hover:text-[#FFF275]"
              >
                Probar mini-simulacro de 5 preguntas
              </Link>
              <a
                href="#modelo"
                className="rounded-xl border-[1.5px] border-[#2D9CDB] px-6 py-3.5 text-[15px] font-semibold text-[#2D9CDB] transition-colors hover:border-[#FFF275] hover:text-[#FFF275]"
              >
                Ver cómo funciona
              </a>
            </div>
          </div>
        </section>

        <MetricasBanco />

        <section id="modelo" className="border-t border-white/10 py-16 md:py-20">
          <div className="mx-auto max-w-6xl px-6">
            <p className="text-xs font-semibold tracking-[0.08em] text-[#2D9CDB] uppercase">
              Cómo funciona
            </p>
            <h2 className="mt-2 text-2xl leading-tight font-bold tracking-[-0.015em] text-[#F8FAFC] md:text-3xl">
              Aprendizaje adaptativo directo en tu celular
            </h2>

            <div className="mt-10 grid gap-6 md:grid-cols-3">
              {PILARES.map((pilar) => (
                <article
                  key={pilar.etiqueta}
                  className={`rounded-xl border border-white/10 border-t-[3px] ${pilar.acentoBorde} bg-[#131E30] p-6 shadow-[0_8px_24px_rgba(0,0,0,0.35)] transition-colors hover:bg-[#1B2A42]`}
                >
                  <p
                    className={`text-xs font-semibold tracking-[0.08em] uppercase ${pilar.acentoEtiqueta}`}
                  >
                    {pilar.etiqueta}
                  </p>
                  <h3 className="mt-3 text-lg font-semibold text-[#F8FAFC]">{pilar.titulo}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#A3B1C6]">
                    {pilar.descripcion}
                  </p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <GuiaYDescarga />
      </main>

      <footer className="border-t border-white/10 py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-6 sm:flex-row sm:items-center">
          <div className="flex items-center gap-3">
            <img
              src="/logo_prepion.png"
              alt="Logo de Prepion"
              className="h-7 w-auto object-contain"
            />
            <span className="text-sm text-[#A3B1C6]">
              Prepion · Equipo GrandTheftCode (Abstracthon 2026)
            </span>
          </div>
          <Link
            to="/guia"
            className="py-2 text-sm font-medium text-[#2D9CDB] hover:text-[#FFF275] hover:underline"
          >
            Guía de uso
          </Link>
          <Link
            to="/admin"
            className="text-sm font-medium text-[#2D9CDB] hover:text-[#FFF275] hover:underline"
          >
            Acceso de administración
          </Link>
          <a
            href="https://github.com/WilHacker/Prepion"
            target="_blank"
            rel="noreferrer"
            className="text-sm font-medium text-[#2D9CDB] transition-colors hover:text-[#FFF275] hover:underline"
          >
            Ver repositorio en GitHub
          </a>
        </div>
      </footer>
    </div>
  );
}
