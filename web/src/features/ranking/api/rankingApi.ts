import { apiClient } from '../../../shared/api/apiClient';

export interface FilaRanking {
  posicion: number;
  alias: string;
  puntaje: number;
  rachaDias: number;
  precisionPorcentaje: number;
  totalRespondidas: number;
  esYo: boolean;
}

export interface Ranking {
  periodo: Periodo;
  materia: string | null;
  top: FilaRanking[];
  totalParticipantes: number;
  generadoEn: string;
}

export type Periodo = 'semanal' | 'general';

const TOP_PUBLICO = 10;

/** Público: solo alias y cifras, sin sesión ni datos personales. */
export async function obtenerRankingPublico(periodo: Periodo) {
  const { data } = await apiClient.get<Ranking>('/ranking', {
    params: { periodo, limite: TOP_PUBLICO },
  });
  return data;
}
