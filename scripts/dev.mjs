// Utilidad de desarrollo local para controlar PostgreSQL (Docker),
// el backend FastAPI en local (con programador interno) y los comandos de Flutter.
import { spawn, spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import {
  closeSync,
  existsSync,
  openSync,
  readFileSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PUERTO_API = 8800;
const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DIR_BACKEND = path.join(RAIZ, 'backend');
const DIR_APP = path.join(RAIZ, 'app');
const DIR_WEB = path.join(RAIZ, 'web');
const RUTA_PID = path.join(os.tmpdir(), 'prepion-backend.pid');
const RUTA_LOG = path.join(os.tmpdir(), 'prepion-backend.log');

const ES_WINDOWS = process.platform === 'win32';
const ADAPTADOR_VIRTUAL =
  /vethernet|wsl|docker|virtual|vmware|vbox|hyper-v|loopback|tailscale|zerotier/i;

function esperar(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function resolverInvocacion(comando, args) {
  if (ES_WINDOWS && (comando === 'flutter' || comando === 'pnpm')) {
    return { bin: 'cmd.exe', cmdArgs: ['/c', comando, ...args] };
  }
  return { bin: comando, cmdArgs: args };
}

function ejecutar(comando, args, opciones = {}) {
  const { bin, cmdArgs } = resolverInvocacion(comando, args);
  const resultado = spawnSync(bin, cmdArgs, {
    cwd: opciones.cwd ?? RAIZ,
    stdio: 'inherit',
  });
  if (resultado.error) {
    console.error(`✖ Error al ejecutar "${comando}": ${resultado.error.message}`);
    process.exit(1);
  }
  if (resultado.status !== 0) {
    process.exit(resultado.status ?? 1);
  }
}

function ejecutarSilencioso(comando, args, opciones = {}) {
  const { bin, cmdArgs } = resolverInvocacion(comando, args);
  return spawnSync(bin, cmdArgs, {
    cwd: opciones.cwd ?? RAIZ,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  });
}

function apiActiva() {
  return new Promise((resolve) => {
    const req = http.get(
      `http://127.0.0.1:${PUERTO_API}/api/health`,
      { timeout: 1500 },
      (res) => {
        res.resume();
        resolve(res.statusCode === 200);
      },
    );
    req.on('timeout', () => {
      req.destroy();
      resolve(false);
    });
    req.on('error', () => resolve(false));
  });
}

function postgresListo() {
  const res = ejecutarSilencioso('docker', [
    'compose',
    'exec',
    '-T',
    'postgres',
    'pg_isready',
    '-q',
  ]);
  return res.status === 0;
}

async function esperarPostgres(intentos = 20) {
  for (let i = 0; i < intentos; i++) {
    if (postgresListo()) return;
    await esperar(1000);
  }
  console.error('✖ PostgreSQL no respondió a tiempo. Revisa `docker compose logs postgres`.');
  process.exit(1);
}

function detectarIpLocal() {
  const interfaces = os.networkInterfaces();
  const fisicas = [];
  const otras = [];

  for (const [nombre, direcciones] of Object.entries(interfaces)) {
    if (!direcciones) continue;
    for (const dir of direcciones) {
      if (dir.family !== 'IPv4' || dir.internal) continue;
      if (ADAPTADOR_VIRTUAL.test(nombre)) {
        otras.push(dir.address);
      } else {
        fisicas.push(dir.address);
      }
    }
  }
  return fisicas[0] ?? otras[0] ?? null;
}

function matarArbolProceso(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return;
  if (ES_WINDOWS) {
    ejecutarSilencioso('taskkill', ['/PID', String(pid), '/T', '/F']);
    return;
  }
  try {
    process.kill(-pid, 'SIGTERM');
  } catch {
    try {
      process.kill(pid, 'SIGTERM');
    } catch {
      // El proceso ya no existe.
    }
  }
}

function buscarPidEnPuerto(puerto) {
  const pids = new Set();
  if (ES_WINDOWS) {
    const res = ejecutarSilencioso('netstat', ['-ano', '-p', 'tcp']);
    if (res.status !== 0 || !res.stdout) return [];
    const sufijo = `:${puerto}`;
    for (const linea of res.stdout.split(/\r?\n/)) {
      const partes = linea.trim().split(/\s+/);
      if (partes.length < 5) continue;
      const [, local, , estado, pidTexto] = partes;
      if (estado !== 'LISTENING' || !local.endsWith(sufijo)) continue;
      const pid = Number(pidTexto);
      if (Number.isInteger(pid) && pid > 0) pids.add(pid);
    }
    return [...pids];
  }

  const res = ejecutarSilencioso('lsof', ['-ti', `tcp:${puerto}`, '-sTCP:LISTEN']);
  if (res.status !== 0 || !res.stdout) return [];
  for (const linea of res.stdout.split(/\r?\n/)) {
    const pid = Number(linea.trim());
    if (Number.isInteger(pid) && pid > 0) pids.add(pid);
  }
  return [...pids];
}

function leerPidGuardado() {
  if (!existsSync(RUTA_PID)) return null;
  const pid = Number(readFileSync(RUTA_PID, 'utf8').trim());
  return Number.isInteger(pid) && pid > 0 ? pid : null;
}

function limpiarPid() {
  try {
    if (existsSync(RUTA_PID)) unlinkSync(RUTA_PID);
  } catch {
    // Ignorar errores al borrar archivo temporal.
  }
}

function imprimirUltimasLineasLog(cantidad = 30) {
  if (!existsSync(RUTA_LOG)) return;
  const lineas = readFileSync(RUTA_LOG, 'utf8').trimEnd().split(/\r?\n/);
  const ultimas = lineas.slice(-cantidad);
  if (ultimas.length === 0) return;
  console.error(`\n--- Últimas líneas de ${RUTA_LOG} ---`);
  console.error(ultimas.join('\n'));
}

async function infraUp() {
  console.log('▶ Levantando PostgreSQL en Docker...');
  ejecutar('docker', ['compose', 'up', '-d', 'postgres']);
  await esperarPostgres();
  console.log('✔ Infraestructura lista:');
  console.log('  - PostgreSQL: localhost:5432');
}

function infraDown() {
  console.log('▶ Deteniendo PostgreSQL en Docker...');
  ejecutar('docker', ['compose', 'stop', 'postgres']);
  console.log('✔ Contenedor postgres detenido.');
}

async function backendUp(enPrimerPlano) {
  if (!existsSync(path.join(RAIZ, '.env'))) {
    console.error('✖ Falta el archivo .env en la raíz. Crea uno con: cp .env.example .env');
    process.exit(1);
  }

  if (!enPrimerPlano && (await apiActiva())) {
    const ip = detectarIpLocal();
    console.log(`✔ El backend ya está corriendo en http://localhost:${PUERTO_API}`);
    if (ip) console.log(`  - Red local: http://${ip}:${PUERTO_API}`);
    return;
  }

  if (!postgresListo()) {
    console.log('▶ PostgreSQL no está listo; iniciando contenedor postgres...');
    ejecutar('docker', ['compose', 'up', '-d', 'postgres']);
    await esperarPostgres();
  }

  console.log('▶ Aplicando migraciones (alembic upgrade head)...');
  ejecutar('uv', ['run', 'alembic', 'upgrade', 'head'], { cwd: DIR_BACKEND });

  const argsUvicorn = [
    'run',
    'uvicorn',
    'app.main:app',
    '--host',
    '0.0.0.0',
    '--port',
    String(PUERTO_API),
    '--reload',
  ];

  if (enPrimerPlano) {
    console.log(`▶ Iniciando backend FastAPI en primer plano (puerto ${PUERTO_API})...`);
    ejecutar('uv', argsUvicorn, { cwd: DIR_BACKEND });
    return;
  }

  console.log(`▶ Iniciando backend FastAPI en segundo plano (puerto ${PUERTO_API})...`);
  const fdLog = openSync(RUTA_LOG, 'w');
  let hijo;
  try {
    hijo = spawn('uv', argsUvicorn, {
      cwd: DIR_BACKEND,
      detached: true,
      windowsHide: true,
      stdio: ['ignore', fdLog, fdLog],
    });
  } finally {
    closeSync(fdLog);
  }

  if (!hijo.pid) {
    console.error('✖ No se pudo iniciar el proceso del backend.');
    process.exit(1);
  }

  writeFileSync(RUTA_PID, String(hijo.pid), 'utf8');
  hijo.unref();

  for (let i = 0; i < 50; i++) {
    if (await apiActiva()) {
      const ip = detectarIpLocal();
      console.log(`✔ Backend encendido (PID ${hijo.pid}):`);
      console.log(`  - Health:    http://localhost:${PUERTO_API}/api/health`);
      console.log(`  - Docs:      http://localhost:${PUERTO_API}/docs`);
      if (ip) console.log(`  - Celular:   http://${ip}:${PUERTO_API}`);
      console.log(`  - Logs:      ${RUTA_LOG}`);
      return;
    }
    await esperar(500);
  }

  console.error('✖ El backend no respondió en /api/health después de 25 s.');
  matarArbolProceso(hijo.pid);
  limpiarPid();
  imprimirUltimasLineasLog(30);
  process.exit(1);
}

async function backendDown() {
  const pidGuardado = leerPidGuardado();
  let detuvoAlgo = false;

  if (pidGuardado !== null) {
    matarArbolProceso(pidGuardado);
    limpiarPid();
    detuvoAlgo = true;
  }

  const pidsPuerto = buscarPidEnPuerto(PUERTO_API);
  for (const pid of pidsPuerto) {
    if (pid !== pidGuardado) {
      matarArbolProceso(pid);
      detuvoAlgo = true;
    }
  }

  if (!detuvoAlgo && !(await apiActiva())) {
    console.log('ℹ El backend ya estaba apagado.');
    return;
  }

  for (let i = 0; i < 10; i++) {
    if (!(await apiActiva()) && buscarPidEnPuerto(PUERTO_API).length === 0) {
      console.log('✔ Backend apagado.');
      return;
    }
    await esperar(300);
  }

  console.error(`✖ El puerto ${PUERTO_API} sigue ocupado después de intentar detener el backend.`);
  process.exit(1);
}

async function backendStatus() {
  const activa = await apiActiva();
  const pidGuardado = leerPidGuardado();
  const pidsPuerto = buscarPidEnPuerto(PUERTO_API);
  const ip = detectarIpLocal();

  console.log('=== Estado de Prepion ===');
  if (activa) {
    const infoPid = pidGuardado ?? pidsPuerto[0] ?? 'desconocido';
    console.log(`API local:  ACTIVA (http://127.0.0.1:${PUERTO_API}/api/health, PID ${infoPid})`);
  } else {
    console.log(`API local:  APAGADA (puerto ${PUERTO_API})`);
  }
  console.log(`IP LAN:     ${ip ? `http://${ip}:${PUERTO_API}` : 'no detectada'}`);
  console.log(`Log API:    ${RUTA_LOG}`);
  console.log('\nContenedor Docker (postgres):');
  ejecutar('docker', ['compose', 'ps', 'postgres']);
}

async function flutterPhone(args) {
  let ipManual = null;
  const argsExtra = [];

  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--') continue;
    if (arg === '--ip' && i + 1 < args.length) {
      ipManual = args[++i];
      continue;
    }
    if (arg.startsWith('--ip=')) {
      ipManual = arg.slice('--ip='.length);
      continue;
    }
    argsExtra.push(arg);
  }

  const ip = ipManual || detectarIpLocal();
  if (!ip) {
    console.error('✖ No se pudo detectar la IP local. Pásala manual con: -- --ip <TU_IP>');
    process.exit(1);
  }

  if (!(await apiActiva())) {
    console.warn(
      '⚠ El backend local no responde en el puerto 8800. Enciéndelo antes con: pnpm run backend:prender',
    );
  }

  const urlApi = `http://${ip}:${PUERTO_API}`;
  console.log(`▶ Ejecutando Flutter para celular físico con API_URL=${urlApi}`);
  ejecutar('flutter', ['run', `--dart-define=API_URL=${urlApi}`, ...argsExtra], { cwd: DIR_APP });
}

function verificarHerramientas() {
  const herramientas = [
    { nombre: 'git', args: ['--version'] },
    { nombre: 'docker', args: ['--version'] },
    { nombre: 'uv', args: ['--version'] },
    { nombre: 'pnpm', args: ['--version'] },
    { nombre: 'flutter', args: ['--version'] },
  ];

  console.log('▶ Verificando herramientas instaladas...');
  const faltantes = [];
  for (const h of herramientas) {
    const res = ejecutarSilencioso(h.nombre, h.args);
    if (res.status === 0) {
      const primeraLinea = (res.stdout || '').trim().split(/\r?\n/)[0] || 'ok';
      console.log(`  ✔ ${h.nombre}: ${primeraLinea}`);
    } else {
      console.error(`  ✖ ${h.nombre}: no encontrado en PATH`);
      faltantes.push(h.nombre);
    }
  }
  if (faltantes.length > 0) {
    console.error(
      `\n✖ Faltan herramientas obligatorias: ${faltantes.join(', ')}. Revisa README.md (sección 3).`,
    );
    process.exit(1);
  }
}

function prepararEnvSiFalta() {
  const rutaEnv = path.join(RAIZ, '.env');
  const rutaEjemplo = path.join(RAIZ, '.env.example');
  if (existsSync(rutaEnv)) {
    console.log('ℹ .env ya existe (no se modifica).');
    return;
  }
  if (!existsSync(rutaEjemplo)) {
    console.error('✖ No se encontró .env.example en la raíz.');
    process.exit(1);
  }
  const tokenRecoleccion = randomBytes(24).toString('base64url');
  const jwtSecreto = randomBytes(36).toString('base64url');
  const contenido = readFileSync(rutaEjemplo, 'utf8')
    .replace('RECOLECCION_TOKEN=cambiar_este_token', `RECOLECCION_TOKEN=${tokenRecoleccion}`)
    .replace(
      'JWT_SECRETO=cambiar_este_secreto_largo_de_al_menos_32_caracteres',
      `JWT_SECRETO=${jwtSecreto}`,
    );
  writeFileSync(rutaEnv, contenido, 'utf8');
  console.log('✔ Archivo .env creado con RECOLECCION_TOKEN y JWT_SECRETO generados.');
  console.log('  ℹ Revisa POSTGRES_PASSWORD / ADMIN_CONTRASENA en .env si deseas personalizarlas.');
}

async function setupInicial(args) {
  const soloVerificar = args.includes('--solo-verificar');
  verificarHerramientas();
  if (soloVerificar) return;

  prepararEnvSiFalta();

  console.log('\n▶ [1/5] Instalando herramientas raíz y hooks de Git (pnpm install)...');
  ejecutar('pnpm', ['install']);

  console.log('\n▶ [2/5] Instalando dependencias del backend (uv sync --all-groups)...');
  ejecutar('uv', ['sync', '--all-groups'], { cwd: DIR_BACKEND });

  console.log('\n▶ [3/5] Instalando dependencias de Flutter (flutter pub get)...');
  ejecutar('flutter', ['pub', 'get'], { cwd: DIR_APP });

  if (existsSync(path.join(DIR_WEB, 'package.json'))) {
    console.log('\n▶ [4/5] Instalando dependencias de la web (pnpm install en web/)...');
    ejecutar('pnpm', ['install'], { cwd: DIR_WEB });
  }

  console.log('\n▶ [5/5] Levantando PostgreSQL en Docker y aplicando migraciones...');
  const dockerOk = ejecutarSilencioso('docker', ['info']).status === 0;
  if (!dockerOk) {
    console.warn(
      '⚠ Docker Desktop no está encendido. Ábrelo y luego corre: pnpm run infra:prender && pnpm run backend:prender',
    );
  } else {
    ejecutar('docker', ['compose', 'up', '-d', 'postgres']);
    await esperarPostgres();
    ejecutar('uv', ['run', 'alembic', 'upgrade', 'head'], { cwd: DIR_BACKEND });
  }

  console.log('\n✔ Proyecto Prepion listo para empezar:');
  console.log('  1. Verificar todo:   pnpm run check');
  console.log('  2. Prender backend:  pnpm run backend:prender  (o pnpm run backend:dev)');
  console.log('  3. Correr Flutter:   pnpm run app:emulador     (o pnpm run app:celular)');
}

function mostrarAyuda() {
  console.log(`Uso: node scripts/dev.mjs <grupo> [accion] [opciones]

Comandos disponibles:
  setup [--solo-verificar]   Instalación inicial: .env, pnpm, uv, flutter, postgres y migraciones
  infra up                   Levanta solo PostgreSQL en Docker
  infra down                 Detiene PostgreSQL en Docker
  backend up [--fg]          Corre migraciones y enciende FastAPI local (:8800)
  backend down               Apaga el backend FastAPI local y libera :8800
  backend status             Muestra estado de API, IP LAN y Docker (postgres)
  all up                     Levanta PostgreSQL y luego el backend local
  all down                   Apaga el backend local y luego PostgreSQL
  flutter phone [--ip <IP>]  Corre Flutter en celular físico apuntando a tu IP:8800`);
}

async function main() {
  const [grupo, accion, ...resto] = process.argv.slice(2);

  if (!grupo || grupo === '--help' || grupo === '-h') {
    mostrarAyuda();
    return;
  }

  if (grupo === 'setup') {
    await setupInicial([accion, ...resto].filter(Boolean));
    return;
  }

  if (grupo === 'infra' && accion === 'up') {
    await infraUp();
    return;
  }
  if (grupo === 'infra' && accion === 'down') {
    infraDown();
    return;
  }
  if (grupo === 'backend' && accion === 'up') {
    await backendUp(resto.includes('--fg'));
    return;
  }
  if (grupo === 'backend' && accion === 'down') {
    await backendDown();
    return;
  }
  if (grupo === 'backend' && accion === 'status') {
    await backendStatus();
    return;
  }
  if (grupo === 'all' && accion === 'up') {
    await infraUp();
    await backendUp(false);
    return;
  }
  if (grupo === 'all' && accion === 'down') {
    await backendDown();
    infraDown();
    return;
  }
  if (grupo === 'flutter' && accion === 'phone') {
    await flutterPhone(resto);
    return;
  }

  console.error(`✖ Comando desconocido: ${[grupo, accion].filter(Boolean).join(' ')}`);
  mostrarAyuda();
  process.exit(1);
}

await main();
