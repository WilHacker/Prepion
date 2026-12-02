import assert from 'node:assert/strict';
import { test } from 'node:test';
import { calificarDemo, faltanPorResponder, type PreguntaDemo } from '../src/features/demo/logica/demo.ts';

const pregunta = (id: string, materia: string, respuesta = 'A'): PreguntaDemo => ({
  id,
  codigo: id,
  materia,
  enunciado: 'e',
  opciones: ['a', 'b', 'c'],
  respuesta,
  explicacion: 'x',
  rutaImagen: null,
  verificada: false,
});

const cinco = [
  pregunta('1', 'Física'),
  pregunta('2', 'Química'),
  pregunta('3', 'Biología'),
  pregunta('4', 'Física', 'B'),
  pregunta('5', 'Química'),
];

test('la nota va sobre 100 y las blancas cuentan como incorrectas', () => {
  const todas = calificarDemo(cinco, { 1: 'A', 2: 'A', 3: 'A', 4: 'B', 5: 'A' });
  const tres = calificarDemo(cinco, { 1: 'A', 2: 'A', 3: 'A', 4: 'C' });

  assert.equal(todas.puntaje, 100);
  assert.equal(todas.aprobado, true);
  assert.equal(tres.puntaje, 60);
  assert.equal(tres.correctas, 3);
});

test('aprueba desde 51 y no antes', () => {
  assert.equal(calificarDemo(cinco, { 1: 'A', 2: 'A' }).aprobado, false); // 40
  assert.equal(calificarDemo(cinco, { 1: 'A', 2: 'A', 3: 'A' }).aprobado, true); // 60
  const dos = [pregunta('1', 'X'), pregunta('2', 'X')];
  assert.equal(calificarDemo(dos, { 1: 'A' }).puntaje, 50);
  assert.equal(calificarDemo(dos, { 1: 'A' }).aprobado, false);
});

test('desglosa por materia', () => {
  const r = calificarDemo(cinco, { 1: 'A', 4: 'C', 2: 'A' });

  assert.deepEqual(r.porMateria, [
    { materia: 'Física', correctas: 1, total: 2 },
    { materia: 'Química', correctas: 1, total: 2 },
    { materia: 'Biología', correctas: 0, total: 1 },
  ]);
});

test('sin preguntas la nota es 0 y no se divide entre cero', () => {
  assert.deepEqual(calificarDemo([], {}), {
    correctas: 0,
    total: 0,
    puntaje: 0,
    aprobado: false,
    porMateria: [],
  });
});

test('cuenta las preguntas que faltan por responder', () => {
  assert.equal(faltanPorResponder(cinco, {}), 5);
  assert.equal(faltanPorResponder(cinco, { 1: 'A', 2: 'B' }), 3);
  assert.equal(faltanPorResponder(cinco, { 1: 'A', 2: 'B', 3: 'C', 4: 'A', 5: 'A' }), 0);
});
