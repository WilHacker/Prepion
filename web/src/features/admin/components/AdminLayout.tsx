import { useQueryClient } from '@tanstack/react-query';
import { NavLink, Outlet } from 'react-router-dom';
import { guardarToken } from '../../../shared/auth/sesion';

const enlace = ({ isActive }: { isActive: boolean }) =>
  `text-sm font-semibold ${isActive ? 'text-glow' : 'text-muted hover:text-glow'}`;

export function AdminLayout() {
  const clienteConsultas = useQueryClient();

  function salir() {
    guardarToken(null);
    clienteConsultas.clear();
  }

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="border-b border-white/10">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4">
          <div className="flex items-center gap-3">
            <img src="/logo_prepion.png" alt="Logo de Prepion" className="h-9 w-auto" />
            <span className="font-bold">Prepion · Administración</span>
          </div>
          <nav aria-label="Administración" className="flex items-center gap-5">
            <NavLink to="/admin" end className={enlace}>
              Resumen
            </NavLink>
            <NavLink to="/admin/examenes" className={enlace}>
              Exámenes
            </NavLink>
            <button type="button" onClick={salir} className="text-sm font-semibold text-sky">
              Cerrar sesión
            </button>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
