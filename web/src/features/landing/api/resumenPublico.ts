import { apiClient } from '../../../shared/api/apiClient';

export interface ResumenPublico {
  preguntasPublicadas: number;
  bancoVersion: number | null;
  ultimaActualizacion: string | null;
}

export async function obtenerResumenPublico() {
  return (await apiClient.get<ResumenPublico>('/publico/resumen')).data;
}
