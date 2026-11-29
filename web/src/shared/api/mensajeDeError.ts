interface ErrorHttp {
  code?: string;
  request?: unknown;
  response?: { data?: { detail?: unknown } };
}

/** Texto para la persona: el `detail` de la API (RFC 9457) o una explicación genérica. */
export function mensajeDeError(error: unknown): string {
  const { code, request, response } = (error ?? {}) as ErrorHttp;
  const detalle = response?.data?.detail;
  if (typeof detalle === 'string') return detalle;
  if (code === 'ECONNABORTED') return 'La API tardó demasiado en responder. Inténtalo de nuevo.';
  if (request && !response) return 'No se pudo conectar con la API. Revisa que esté encendida.';
  return 'Algo salió mal. Inténtalo de nuevo.';
}
