// Solo se guarda el token (sessionStorage: se borra al cerrar la pestaña).
// El rol nunca se lee del navegador: lo confirma la API con GET /auth/yo.
const CLAVE = 'prepion.token';
const oyentes = new Set<() => void>();

export function leerToken(): string | null {
  return sessionStorage.getItem(CLAVE);
}

export function guardarToken(token: string | null): void {
  if (token === null) {
    sessionStorage.removeItem(CLAVE);
  } else {
    sessionStorage.setItem(CLAVE, token);
  }
  oyentes.forEach((avisar) => avisar());
}

export function suscribirSesion(avisar: () => void): () => void {
  oyentes.add(avisar);
  return () => void oyentes.delete(avisar);
}
