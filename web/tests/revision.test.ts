import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  cambiosDe,
  edicionDe,
  etiquetaMotivo,
  etiquetaRevision,
  problemaDeEdicion,
  puedeAprobar,
  type PreguntaAdmin,
} from '../src/features/admin/logica/revision.ts';

const pregunta: PreguntaAdmin = {
  id: 'p1',
  codigo: 'A1',
  enunciado: 'Enunciado',
  opciones: ['uno', 'dos', 'tres'],
  respuesta: 'A',
  explicacion: 'Porque sí',
  rutaImagen: null,
  verificada: false,
};

test('la edición trae cinco casillas aunque la pregunta tenga tres opciones', () => {
  assert.deepEqual(edicionDe(pregunta).opciones, ['uno', 'dos', 'tres', '', '']);
});

test('sin tocar nada no hay nada que guardar', () => {
  assert.equal(cambiosDe(pregunta, edicionDe(pregunta)), null);
  const conEspacios = { ...edicionDe(pregunta), enunciado: '  Enunciado ' };
  assert.equal(cambiosDe(pregunta, conEspacios), null);
});

test('solo viaja lo que cambió y se recortan las opciones vacías del final', () => {
  const editado = { ...edicionDe(pregunta), respuesta: 'B', opciones: ['uno', 'DOS', 'tres', ' ', ''] };

  assert.deepEqual(cambiosDe(pregunta, editado), { respuesta: 'B', opciones: ['uno', 'DOS', 'tres'] });
});

test('detecta un cambio de enunciado y de explicación', () => {
  const editado = { ...edicionDe(pregunta), enunciado: ' Nuevo ', explicacion: 'Otra' };

  assert.deepEqual(cambiosDe(pregunta, editado), { enunciado: 'Nuevo', explicacion: 'Otra' });
});

test('avisa lo mismo que rechazaría la API', () => {
  const base = edicionDe(pregunta);

  assert.equal(problemaDeEdicion(base), null);
  assert.match(problemaDeEdicion({ ...base, explicacion: ' ' })!, /explicación/);
  assert.match(problemaDeEdicion({ ...base, enunciado: '' })!, /enunciado/);
  assert.match(problemaDeEdicion({ ...base, opciones: ['uno', '', 'tres', '', ''] })!, /vacía/);
  assert.match(problemaDeEdicion({ ...base, respuesta: 'E' })!, /opción E/);
});

test('quien ya aprobó no puede aprobar otra vez', () => {
  assert.equal(puedeAprobar({ pregunta, aprobaciones: 1, aprobadaPorMi: true }), false);
  assert.equal(puedeAprobar({ pregunta, aprobaciones: 1, aprobadaPorMi: false }), true);
});

test('explica en qué punto está la revisión', () => {
  assert.match(etiquetaRevision({ pregunta, aprobaciones: 0, aprobadaPorMi: false }), /Sin revisar/);
  assert.match(etiquetaRevision({ pregunta, aprobaciones: 1, aprobadaPorMi: false }), /1 de 2/);
  assert.match(etiquetaRevision({ pregunta, aprobaciones: 1, aprobadaPorMi: true }), /otra persona/);
});

test('traduce los motivos y deja pasar los desconocidos', () => {
  assert.equal(etiquetaMotivo('respuesta_incorrecta'), 'La respuesta es incorrecta');
  assert.equal(etiquetaMotivo('algo_nuevo'), 'algo_nuevo');
});
