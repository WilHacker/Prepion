import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { mensajeDeError } from '../src/shared/api/mensajeDeError.ts';
import { guardarToken, leerToken, suscribirSesion } from '../src/shared/auth/sesion.ts';

const datos = new Map<string, string>();
Object.assign(globalThis, {
  sessionStorage: {
    getItem: (clave: string) => datos.get(clave) ?? null,
    setItem: (clave: string, valor: string) => void datos.set(clave, valor),
    removeItem: (clave: string) => void datos.delete(clave),
  },
});

beforeEach(() => datos.clear());

test('guarda el token y lo borra al cerrar la sesión', () => {
  guardarToken('abc');
  assert.equal(leerToken(), 'abc');

  guardarToken(null);
  assert.equal(leerToken(), null);
  assert.equal(datos.size, 0);
});

test('avisa los cambios de sesión hasta que se cancela la suscripción', () => {
  let avisos = 0;
  const cancelar = suscribirSesion(() => (avisos += 1));

  guardarToken('abc');
  cancelar();
  guardarToken(null);

  assert.equal(avisos, 1);
});

test('muestra el detalle que envía la API', () => {
  const error = { response: { status: 409, data: { detail: 'No hay un banco publicado' } } };

  assert.equal(mensajeDeError(error), 'No hay un banco publicado');
});

test('explica cuando no hay conexión o se agotó la espera', () => {
  assert.match(mensajeDeError({ request: {} }), /No se pudo conectar/);
  assert.match(mensajeDeError({ code: 'ECONNABORTED', request: {} }), /tardó demasiado/);
});

test('no muestra detalles que no son texto ni errores desconocidos', () => {
  const validacion = { response: { status: 422, data: { detail: [{ loc: ['body'] }] } } };

  assert.match(mensajeDeError(validacion), /Algo salió mal/);
  assert.match(mensajeDeError(new Error('traza interna')), /Algo salió mal/);
});
