import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#0B1320] px-6 text-center text-[#F8FAFC]">
      <img
        src="/logo_prepion.png"
        alt="Logo de Prepion"
        className="mb-6 h-16 w-auto object-contain"
      />
      <p className="text-xs font-semibold tracking-[0.08em] text-[#F9C80E] uppercase">Error 404</p>
      <h1 className="mt-2 text-3xl font-extrabold tracking-[-0.02em] md:text-4xl">
        Página no encontrada
      </h1>
      <p className="mt-3 max-w-md text-base text-[#A3B1C6]">
        La ruta que buscas no existe o todavía está en construcción.
      </p>
      <Link
        to="/"
        className="mt-8 rounded-xl bg-[#F86624] px-6 py-3 text-[15px] font-semibold text-[#0B1320] transition-shadow hover:shadow-[0_0_16px_rgba(248,102,36,0.4)]"
      >
        Volver al inicio
      </Link>
    </div>
  );
}
