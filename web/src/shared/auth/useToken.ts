import { useSyncExternalStore } from 'react';
import { leerToken, suscribirSesion } from './sesion';

export function useToken(): string | null {
  return useSyncExternalStore(suscribirSesion, leerToken);
}
