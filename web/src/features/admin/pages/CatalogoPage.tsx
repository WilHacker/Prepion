import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { Estado } from '../../../shared/components/Estado';
import { actualizarCatalogo, listarExamenes, type EstadoExamen } from '../api/adminApi';
import { FilaExamen } from '../components/FilaExamen';
import { useLoteDescargas } from '../components/useLoteDescargas';
import { agruparPorAnio } from '../logica/catalogo';

const FILTROS: [EstadoExamen | '', string][] = [
  ['', 'Todos'],
  ['descargado', 'Descargados'],
  ['nuevo', 'Pendientes'],
  ['con_error', 'Con error'],
];
const BOTON = 'rounded-xl px-4 py-2 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-50';

export function CatalogoPage() {
  const clienteConsultas = useQueryClient();
  const examenes = useQuery({ queryKey: ['examenes'], queryFn: listarExamenes });
  const actualizar = useMutation({
    mutationFn: actualizarCatalogo,
    onSuccess: () => clienteConsultas.invalidateQueries({ queryKey: ['examenes'] }),
  });
  const lote = useLoteDescargas();
  const [filtro, setFiltro] = useState<EstadoExamen | ''>('');
  const [marcados, setMarcados] = useState<ReadonlySet<string>>(new Set());

  const todos = examenes.data ?? [];
  const visibles = todos.filter((e) => !filtro || e.estado === filtro);
  const pendientes = visibles.filter((e) => e.estado !== 'descargado');
  const seleccion = todos.filter((e) => e.estado !== 'descargado' && marcados.has(e.archivo));
  const ocupado = lote.avance !== null;

  function alternar(archivo: string) {
    const copia = new Set(marcados);
    if (!copia.delete(archivo)) copia.add(archivo);
    setMarcados(copia);
  }

  function descargar() {
    const archivos = seleccion.map((e) => e.archivo);
    setMarcados(new Set());
    void lote.iniciar(archivos);
  }

  return (
    <>
      <h1 className="text-2xl font-bold">Catálogo de exámenes</h1>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <label className="text-sm text-muted">
          Estado{' '}
          <select
            value={filtro}
            onChange={(e) => setFiltro(e.target.value as EstadoExamen | '')}
            className="ml-1 rounded-lg border border-white/10 bg-surface px-3 py-2 text-ink"
          >
            {FILTROS.map(([valor, texto]) => (
              <option key={valor} value={valor}>
                {texto}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          disabled={ocupado || actualizar.isPending}
          onClick={() => actualizar.mutate()}
          className={`${BOTON} border border-sky text-sky`}
        >
          {actualizar.isPending ? 'Consultando el portal…' : 'Actualizar catálogo'}
        </button>
        <button
          type="button"
          disabled={ocupado || pendientes.length === 0}
          onClick={() => setMarcados(new Set(pendientes.map((e) => e.archivo)))}
          className={`${BOTON} text-sky`}
        >
          Marcar todos los pendientes
        </button>
        <button
          type="button"
          disabled={ocupado || seleccion.length === 0}
          onClick={descargar}
          className={`${BOTON} bg-solar text-canvas`}
        >
          Descargar selección ({seleccion.length})
        </button>
      </div>

      {actualizar.isError && (
        <p role="alert" className="mt-3 text-gold">
          {mensajeDeError(actualizar.error)}
        </p>
      )}
      <p role="status" className="mt-3 text-sky empty:mt-0">
        {actualizar.isSuccess &&
          `El portal publica ${actualizar.data.encontrados} exámenes. Catálogo actualizado.`}
      </p>

      {lote.avance && (
        <div className="mt-4 flex flex-wrap items-center gap-4 rounded-xl border border-white/10 bg-surface p-4">
          <p role="status">
            Descargando: {lote.avance.hechos} de {lote.avance.total}
          </p>
          <progress value={lote.avance.hechos} max={lote.avance.total} className="grow" />
          <button
            type="button"
            disabled={lote.cancelando}
            onClick={lote.cancelar}
            className={`${BOTON} text-gold`}
          >
            {lote.cancelando ? 'Terminando la actual…' : 'Cancelar'}
          </button>
        </div>
      )}
      {lote.resultado && (
        <div role="status" className="mt-4 rounded-xl border border-white/10 bg-surface p-4 text-sm">
          <p className="font-semibold">
            {lote.resultado.cancelado ? 'Lote cancelado. ' : 'Lote terminado. '}
            Descargados: {lote.resultado.descargados} · con error: {lote.resultado.errores.length}
          </p>
          <ul className="mt-2 text-gold">
            {lote.resultado.errores.map((e) => (
              <li key={e.archivo}>
                {e.archivo}: {e.motivo}
              </li>
            ))}
          </ul>
        </div>
      )}

      <Estado consulta={examenes} cargando="Cargando el catálogo (la primera vez analiza los PDF)…" />
      {examenes.isSuccess && visibles.length === 0 && (
        <p className="mt-6 text-muted">No hay exámenes con este filtro.</p>
      )}
      {agruparPorAnio(visibles).map(([anio, lista]) => (
        <section key={anio} className="mt-8">
          <h2 className="text-lg font-bold">
            {anio} <span className="text-sm font-normal text-muted">({lista.length})</span>
          </h2>
          <ul className="mt-3 space-y-2">
            {lista.map((examen) => (
              <FilaExamen
                key={examen.archivo}
                examen={examen}
                marcado={marcados.has(examen.archivo)}
                deshabilitado={ocupado}
                alMarcar={() => alternar(examen.archivo)}
              />
            ))}
          </ul>
        </section>
      ))}
    </>
  );
}
