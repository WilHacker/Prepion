import assert from 'node:assert/strict';
import { test } from 'node:test';
import { agruparPorAnio, descargarEnLote } from '../src/features/admin/logica/catalogo.ts';

const examen = (archivo: string, titulo = '') => ({ archivo, titulo });

test('agrupa por año, del más reciente al más antiguo, y deja al final los sin año', () => {
  const grupos = agruparPorAnio([
    examen('158_3ra-op-1-2018.pdf'),
    examen('2026-1-1op.pdf'),
    examen('virtual.pdf'),
    examen('1-op-1-2023.pdf'),
    examen('raro.pdf', 'Examen 2023'),
  ]);

  assert.deepEqual(
    grupos.map(([anio, lista]) => [anio, lista.length]),
    [['2026', 1], ['2023', 2], ['2018', 1], ['Sin año', 1]],
  );
});

test('descarga uno por uno informando el avance y no aborta por un error', async () => {
  const orden: string[] = [];
  const avances: number[] = [];

  const resultado = await descargarEnLote(['a', 'b', 'c'], {
    descargar: async (archivo) => {
      orden.push(`inicio ${archivo}`);
      await Promise.resolve();
      orden.push(`fin ${archivo}`);
      if (archivo === 'b') throw new Error('roto');
    },
    explicar: (error) => (error as Error).message,
    alAvanzar: (hechos) => avances.push(hechos),
    cancelado: () => false,
  });

  assert.deepEqual(orden, ['inicio a', 'fin a', 'inicio b', 'fin b', 'inicio c', 'fin c']);
  assert.deepEqual(avances, [1, 2, 3]);
  assert.deepEqual(resultado, {
    descargados: 2,
    errores: [{ archivo: 'b', motivo: 'roto' }],
    cancelado: false,
  });
});

test('al cancelar no empieza más descargas', async () => {
  const pedidos: string[] = [];

  const resultado = await descargarEnLote(['a', 'b', 'c'], {
    descargar: async (archivo) => void pedidos.push(archivo),
    explicar: String,
    alAvanzar: () => {},
    cancelado: () => pedidos.length === 1,
  });

  assert.deepEqual(pedidos, ['a']);
  assert.equal(resultado.cancelado, true);
  assert.equal(resultado.descargados, 1);
});
