import { useQuery } from '@tanstack/react-query';
import { useEffect } from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { guardarToken } from '../../../shared/auth/sesion';
import { useToken } from '../../../shared/auth/useToken';
import { esAdmin, obtenerCuenta, puedeRevisar, type Cuenta } from '../api/adminApi';

interface Props {
  /** Quién entra; la API confirma el rol, nunca se lee del navegador. */
  permite?: (cuenta: Cuenta) => boolean;
  /** A dónde mandar a quien tiene sesión válida pero no este permiso. */
  alNoPermitir?: string;
}

/** Deja pasar solo si la API confirma que el token es de alguien con el permiso pedido. */
export function RequireAdmin({ permite = puedeRevisar, alNoPermitir }: Props) {
  const token = useToken();
  const cuenta = useQuery({
    queryKey: ['cuenta', token],
    queryFn: obtenerCuenta,
    enabled: token !== null,
    retry: false,
  });
  const sinPermiso = cuenta.data !== undefined && !puedeRevisar(cuenta.data);
  const sinEstePermiso = cuenta.data !== undefined && !sinPermiso && !permite(cuenta.data);

  useEffect(() => {
    if (sinPermiso) guardarToken(null);
  }, [sinPermiso]);

  if (token === null || sinPermiso) return <Navigate to="/admin/login" replace />;
  if (sinEstePermiso && alNoPermitir) return <Navigate to={alNoPermitir} replace />;
  if (cuenta.data) return <Outlet />;

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-canvas px-6 text-center text-muted">
      {cuenta.isError ? (
        <>
          <p role="alert">{mensajeDeError(cuenta.error)}</p>
          <button type="button" onClick={() => void cuenta.refetch()} className="font-semibold text-sky">
            Reintentar
          </button>
        </>
      ) : (
        <p role="status">Comprobando tu sesión…</p>
      )}
    </main>
  );
}

/** Solo administradores (exámenes, curación, tareas del sistema); los revisores van a sus reportes. */
export const soloAdmin = esAdmin;
