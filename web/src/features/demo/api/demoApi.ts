import { apiClient } from '../../../shared/api/apiClient';
import { env } from '../../../shared/config/env';
import type { PreguntaDemo } from '../logica/demo';

export interface DemoSimulacro {
  preguntas: PreguntaDemo[];
  puntosPorPregunta: number;
}

export async function obtenerDemo() {
  return (await apiClient.get<DemoSimulacro>('/publico/demo-simulacro')).data;
}

export const urlImagenDemo = (nombre: string) =>
  `${env.apiUrl}/preguntas/imagenes/${encodeURIComponent(nombre)}`;
