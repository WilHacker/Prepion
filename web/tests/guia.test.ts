import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  PASOS_INSTALACION,
  PREGUNTAS_FRECUENTES,
  RUTINA_DIARIA,
  SIN_INTERNET,
} from '../src/features/guia/logica/contenido.ts';

test('la guía cubre instalación, rutina diaria, uso sin internet y preguntas', () => {
  assert.equal(PASOS_INSTALACION.length, 4);
  assert.equal(RUTINA_DIARIA.length, 4);
  assert.ok(SIN_INTERNET.length >= 3);
  assert.ok(PREGUNTAS_FRECUENTES.length >= 5);
});

test('ningún paso ni pregunta queda sin texto ni repetido', () => {
  const textos = [
    ...PASOS_INSTALACION.flatMap((p) => [p.titulo, p.texto]),
    ...RUTINA_DIARIA.flatMap((p) => [p.titulo, p.texto]),
    ...SIN_INTERNET,
    ...PREGUNTAS_FRECUENTES.flatMap((p) => [p.pregunta, p.respuesta]),
  ];

  assert.ok(textos.every((t) => t.trim().length > 10));
  const preguntas = PREGUNTAS_FRECUENTES.map((p) => p.pregunta);
  assert.equal(new Set(preguntas).size, preguntas.length);
});

test('dice las reglas del simulacro igual que la app', () => {
  const rutina = RUTINA_DIARIA.map((p) => p.texto).join(' ');

  assert.match(rutina, /10 preguntas, 45 minutos/);
  assert.match(rutina, /20 preguntas, 90 minutos/);
  assert.match(rutina, /51 o más/);
});

test('explica que se puede usar sin cuenta y gratis', () => {
  const respuestas = PREGUNTAS_FRECUENTES.map((p) => `${p.pregunta} ${p.respuesta}`).join(' ');

  assert.match(respuestas, /gratuita/);
  assert.match(respuestas, /Puedes usar toda la app sin registrarte/);
});
