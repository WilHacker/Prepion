import axios, { isAxiosError } from 'axios';
import { guardarToken, leerToken } from '../auth/sesion';
import { env } from '../config/env';

export const apiClient = axios.create({
  baseURL: env.apiUrl,
  timeout: 15_000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

apiClient.interceptors.request.use((peticion) => {
  const token = leerToken();
  if (token) peticion.headers.Authorization = `Bearer ${token}`;
  return peticion;
});

apiClient.interceptors.response.use(undefined, (error: unknown) => {
  // Con sesión enviada, 401/403 significa que venció o perdió el rol: se cierra.
  if (isAxiosError(error) && error.config?.headers.Authorization) {
    const estado = error.response?.status;
    if (estado === 401 || estado === 403) guardarToken(null);
  }
  return Promise.reject(error);
});
