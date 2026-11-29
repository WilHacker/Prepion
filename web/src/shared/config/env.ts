const URL_API_POR_DEFECTO = 'http://localhost:8800/api';

export const env = {
  apiUrl: import.meta.env.VITE_API_URL?.trim() || URL_API_POR_DEFECTO,
  /** Sin enlace, la landing muestra la descarga como "Próximamente". */
  apkUrl: import.meta.env.VITE_APK_URL?.trim() || null,
} as const;
