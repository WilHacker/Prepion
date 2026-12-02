import { useMutation } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { guardarToken } from '../../../shared/auth/sesion';
import { useToken } from '../../../shared/auth/useToken';
import { iniciarSesion, puedeRevisar } from '../api/adminApi';

const CAMPO =
  'mt-1.5 w-full rounded-xl border border-white/10 bg-canvas px-4 py-3 text-ink focus:border-sky';

export function LoginPage() {
  const token = useToken();
  const acceso = useMutation({
    mutationFn: async (datos: { correo: string; contrasena: string }) => {
      const sesion = await iniciarSesion(datos.correo, datos.contrasena);
      if (!puedeRevisar(sesion.cuenta)) return false;
      guardarToken(sesion.token);
      return true;
    },
  });

  if (token !== null) return <Navigate to="/admin" replace />;

  function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const formulario = new FormData(evento.currentTarget);
    acceso.mutate({
      correo: String(formulario.get('correo')).trim(),
      contrasena: String(formulario.get('contrasena')),
    });
  }

  const error = acceso.isError
    ? mensajeDeError(acceso.error)
    : acceso.data === false && 'Esta sección es solo para administradores y revisores.';

  return (
    <main className="flex min-h-screen items-center justify-center bg-canvas px-4 text-ink">
      <form
        onSubmit={enviar}
        className="w-full max-w-sm rounded-2xl border border-white/10 bg-surface p-8"
      >
        <img src="/logo_prepion.png" alt="Logo de Prepion" className="h-12 w-auto" />
        <h1 className="mt-5 text-2xl font-bold">Panel de administración</h1>

        <label className="mt-6 block text-sm font-medium text-muted">
          Correo
          <input name="correo" type="email" autoComplete="username" required className={CAMPO} />
        </label>
        <label className="mt-4 block text-sm font-medium text-muted">
          Contraseña
          <input
            name="contrasena"
            type="password"
            autoComplete="current-password"
            required
            className={CAMPO}
          />
        </label>

        {error && (
          <p role="alert" className="mt-4 text-sm text-gold">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={acceso.isPending}
          className="mt-6 w-full rounded-xl bg-solar px-6 py-3 font-semibold text-canvas disabled:cursor-wait disabled:opacity-70"
        >
          {acceso.isPending ? 'Ingresando…' : 'Ingresar'}
        </button>
        <Link to="/" className="mt-4 block text-center text-sm text-sky hover:text-glow">
          Volver al inicio
        </Link>
      </form>
    </main>
  );
}
