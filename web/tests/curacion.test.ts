import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  aEntrada,
  borradorInicial,
  problemaDe,
  problemaDeImagen,
} from '../src/features/admin/logica/curacion.ts';

const extraida = {
  codigo: 'A1',
  materia: 'Física',
  enunciado: 'Enunciado',
  opciones: ['uno', 'dos', 'tres'],
  requiereImagen: false,
};
const marcado = (cambios = {}) => ({ ...borradorInicial(extraida), respuesta: 'B', ...cambios });

test('el borrador trae cinco casillas y ninguna respuesta marcada', () => {
  const borrador = borradorInicial(extraida);

  assert.deepEqual(borrador.opciones, ['uno', 'dos', 'tres', '', '']);
  assert.equal(borrador.respuesta, '');
});

test('detecta lo mismo que rechazaría la API', () => {
  assert.equal(problemaDe(marcado()), null);
  assert.match(problemaDe(marcado({ enunciado: '  ' }))!, /enunciado/);
  assert.match(problemaDe(marcado({ opciones: ['uno', '', '', '', ''] }))!, /2 opciones/);
  assert.match(problemaDe(marcado({ opciones: ['uno', '', 'tres', '', ''] }))!, /vacía/);
  assert.match(problemaDe(marcado({ respuesta: 'E' }))!, /opción E/);
  assert.match(problemaDe(marcado({ respuesta: '' }))!, /respuesta/);
});

test('la entrada lleva las correcciones y completa tema y explicación vacíos', () => {
  const entrada = aEntrada(extraida, '2026-1-1op.pdf', marcado({ enunciado: ' Corregido ' }));

  assert.deepEqual(entrada, {
    codigo: 'A1',
    respuesta: 'B',
    enunciado: 'Corregido',
    opciones: ['uno', 'dos', 'tres', '', ''],
    tema: 'Física',
    explicacion: 'Revisada desde el examen oficial 2026-1-1op.pdf.',
  });
});

test('respeta el tema y la explicación escritos', () => {
  const entrada = aEntrada(extraida, 'x.pdf', marcado({ tema: ' Cinemática ', explicacion: ' Porque ' }));

  assert.equal(entrada.tema, 'Cinemática');
  assert.equal(entrada.explicacion, 'Porque');
});

test('sin tocar la imagen el campo no viaja; con nombre o null sí', () => {
  assert.equal('rutaImagen' in aEntrada(extraida, 'x.pdf', marcado()), false);
  assert.equal(aEntrada(extraida, 'x.pdf', marcado({ imagen: 'a_1.png' })).rutaImagen, 'a_1.png');
  assert.equal(aEntrada(extraida, 'x.pdf', marcado({ imagen: null })).rutaImagen, null);
});

test('valida tipo y tamaño de la imagen como la API', () => {
  assert.equal(problemaDeImagen({ type: 'image/webp', size: 1000 }), null);
  assert.match(problemaDeImagen({ type: 'image/gif', size: 1000 })!, /PNG, JPEG o WebP/);
  assert.match(problemaDeImagen({ type: 'image/png', size: 3 * 1024 * 1024 })!, /2 MB/);
  assert.match(problemaDeImagen({ type: 'image/png', size: 0 })!, /2 MB/);
});
