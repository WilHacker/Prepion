import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { descargarExamen } from '../api/adminApi';
import { descargarEnLote, type ResultadoLote } from '../logica/catalogo';

export function useLoteDescargas() {
  const clienteConsultas = useQueryClient();
  const [avance, setAvance] = useState<{ hechos: number; total: number } | null>(null);
  const [resultado, setResultado] = useState<ResultadoLote | null>(null);
  const [cancelando, setCancelando] = useState(false);
  const detener = useRef(false);

  // Salir de la pantalla cancela las descargas que aún no empezaron.
  useEffect(() => {
    detener.current = false;
    return () => {
      detener.current = true;
    };
  }, []);

  async function iniciar(archivos: string[]) {
    detener.current = false;
    setCancelando(false);
    setResultado(null);
    setAvance({ hechos: 0, total: archivos.length });
    const final = await descargarEnLote(archivos, {
      descargar: descargarExamen,
      explicar: mensajeDeError,
      alAvanzar: (hechos) => setAvance({ hechos, total: archivos.length }),
      cancelado: () => detener.current,
    });
    setResultado(final);
    setAvance(null);
    await clienteConsultas.invalidateQueries({ queryKey: ['examenes'] });
    await clienteConsultas.invalidateQueries({ queryKey: ['resumen'] });
  }

  function cancelar() {
    detener.current = true;
    setCancelando(true);
  }

  return { avance, resultado, cancelando, iniciar, cancelar };
}
