<div align="center">

# ⚡ Prepion

**App móvil gratuita y offline-first para preparar el examen de ingreso a la Facultad de Ciencias y Tecnología (FCyT — UMSS) con preguntas de exámenes reales.**

[![Abstracthon 2026](https://img.shields.io/badge/Hackat%C3%B3n-Abstracthon%202026-F86624?style=for-the-badge)](https://github.com/WilHacker/Prepion)
[![Track Educación](https://img.shields.io/badge/Track-02%20Educaci%C3%B3n-2D9CDB?style=for-the-badge)](#)
[![Flutter](https://img.shields.io/badge/Flutter-3.50.1-02569B?style=for-the-badge&logo=flutter&logoColor=white)](app/README.md)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.13-009688?style=for-the-badge&logo=fastapi&logoColor=white)](backend/README.md)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](docker-compose.yml)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](docker-compose.yml)

*Cada día te recuerda practicar, repite lo que fallas con repaso espaciado (**FSRS**), estima tu dominio por tema (**BKT**) y calibra la dificultad de las preguntas (**IRT**). Funciona 100 % sin internet.*

</div>

---

## Índice

1. [Cómo iniciar rápido (resumen)](#-1-cómo-iniciar-rápido-resumen)
2. [Qué necesitas instalar](#-2-qué-necesitas-instalar)
3. [Instalación paso a paso desde cero](#-3-instalación-paso-a-paso-desde-cero)
4. [Configuración y puesta en marcha (una sola vez)](#-4-configuración-y-puesta-en-marcha-una-sola-vez)
5. [Arquitectura Cliente–Servidor (Diagramas)](#-5-arquitectura-clienteservidor-diagramas)
6. [Diseño de Bases de Datos (Servidor y Móvil)](#-6-diseño-de-bases-de-datos-servidor-y-móvil)
7. [Flujos del Sistema: App Móvil, Programador Interno y ML](#-7-flujos-del-sistema-app-móvil-programador-interno-y-ml)
8. [Estructura del monorepo](#-8-estructura-del-monorepo)
9. [Trabajar día a día](#-9-trabajar-día-a-día)
10. [Calidad, pruebas y commits](#-10-calidad-pruebas-y-commits)
11. [Agentes y skills de IA incluidos](#-11-agentes-y-skills-de-ia-incluidos)
12. [Solución de problemas](#-12-solución-de-problemas)
13. [Equipo y Autores](#-13-equipo-y-autores)

---

## 🚀 1. Cómo iniciar rápido (resumen)

Si ya tienes las herramientas de la [Sección 2](#-2-qué-necesitas-instalar), levanta todo el entorno local en 4 pasos:

```bash
# 1. Clonar el repositorio
git clone https://github.com/WilHacker/Prepion.git
cd Prepion

# 2. Instalación inicial automática (Node/pnpm, backend uv, Flutter y plantilla .env)
pnpm run setup
# Edita .env con tus contraseñas, RECOLECCION_TOKEN y JWT_SECRETO

# 3. Levantar PostgreSQL y la API (con migraciones y programador interno)
pnpm run todo:prender

# 4. Verificar que todo compila y pasa pruebas (>= 80 % cobertura)
pnpm run check
```

Luego corre la app móvil en tu emulador o celular:
```bash
pnpm run app:emulador
# O en celular físico por USB en la misma Wi-Fi:
pnpm run app:celular
```

---

## 🛠️ 2. Qué necesitas instalar

| Herramienta | Versión probada | Para qué se usa |
|---|---|---|
| **Git** | 2.5x | Clonar el repositorio y controlar versiones |
| **Docker Desktop** (con Compose) | Docker 29 · Compose 5 | Correr PostgreSQL, API (con migraciones y programador interno) y ML bajo demanda |
| **Python** | 3.13 | Backend FastAPI y scripts de extracción/ML |
| **uv** | 0.12 | Gestor rápido de entornos y paquetes Python |
| **Node.js** | 22 o superior | Herramientas de calidad del monorepo |
| **pnpm** | 11 | Hooks de Git (`husky`), `lint-staged`, `commitlint` y scripts raíz |
| **Flutter** (incluye Dart) | Flutter 3.50.1 · Dart 3.14 | App móvil multiplataforma (Android / iOS) |
| **Android Studio** | 2026.x | SDK de Android, emulador y herramientas nativas |
| **Componentes Android SDK** | Plataforma **37**, **NDK 28.2.13676358**, Command-line Tools | Compilar el APK para Android |

> Las instrucciones están pensadas para **Windows** (entorno del equipo). En macOS o Linux los pasos y comandos del proyecto son los mismos; solo cambia el gestor de instalación y el `PATH`.

---

## 📦 3. Instalación paso a paso desde cero

Después de instalar cada herramienta, **cierra y vuelve a abrir la terminal** para que reconozca los comandos nuevos.

### 3.1 Git
1. Descarga e instala desde <https://git-scm.com/downloads>.
2. Verifica y configura tu identidad:
```bash
git --version
git config --global user.name "Tu Nombre"
git config --global user.email "tu-correo@ejemplo.com"
```

### 3.2 Docker Desktop
1. Descarga e instala desde <https://www.docker.com/products/docker-desktop/> (en Windows deja activado **WSL 2**).
2. Abre Docker Desktop y espera a que el motor esté en ejecución.
3. Verifica:
```bash
docker --version
docker compose version
```

### 3.3 Python 3.13 y `uv`
1. Instala Python 3.13 desde <https://www.python.org/downloads/> marcando **"Add python.exe to PATH"**.
2. Instala `uv` en PowerShell:
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
3. Verifica:
```bash
python --version
uv --version
```

### 3.4 Node.js y `pnpm`
1. Instala Node.js (LTS ≥ 22) desde <https://nodejs.org/>.
2. Instala `pnpm` y verifica:
```bash
npm install -g pnpm
node --version
pnpm --version
```

### 3.5 Flutter
1. Clona Flutter estable en tu carpeta de usuario:
```bash
git clone --depth 1 -b stable https://github.com/flutter/flutter.git C:\Users\<tu-usuario>\flutter
```
2. Agrega `flutter\bin` al `PATH` del usuario en PowerShell:
```powershell
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";C:\Users\<tu-usuario>\flutter\bin", "User")
```
3. Abre una terminal nueva y verifica:
```bash
flutter --version
```

### 3.6 Android Studio y componentes del SDK
1. Instala [Android Studio](https://developer.android.com/studio) y ábrelo una vez para descargar el SDK en `C:\Users\<tu-usuario>\AppData\Local\Android\Sdk`.
2. Abre **SDK Manager**:
   - **SDK Platforms:** marca **Android SDK Platform 37** (requerido por `flutter_local_notifications`).
   - **SDK Tools** (marca *Show Package Details*):
     - **Android SDK Command-line Tools (latest)**
     - **NDK (Side by side) → 28.2.13676358**
     - **Android SDK Platform-Tools**
3. Acepta las licencias y verifica el entorno:
```bash
flutter doctor --android-licenses
flutter doctor
```
Debe mostrar `[√]` en **Flutter** y **Android toolchain**.

### 3.7 Emulador o celular físico
- **Emulador:** en Android Studio → *Device Manager → Create Device*, elige un teléfono e imagen reciente y arráncalo.
- **Celular físico:** activa *Opciones de desarrollador → Depuración por USB*, conéctalo por cable y confirma con:
```bash
flutter devices
```

---

## ⚙️ 4. Configuración y puesta en marcha (una sola vez)

### 4.1 Variables de entorno (`.env`)
Copia la plantilla y personaliza los secretos:
```bash
cp .env.example .env
```

| Variable | Obligatoria | Descripción |
|---|---|---|
| `POSTGRES_USER` | Sí | Usuario de PostgreSQL (por defecto `prepion`) |
| `POSTGRES_PASSWORD` | Sí | Contraseña de PostgreSQL (úsalas igual en `DATABASE_URL`) |
| `POSTGRES_DB` | Sí | Nombre de la base de datos (`prepion`) |
| `DATABASE_URL` | Sí (local) | Cadena SQLAlchemy/psycopg para correr el backend desde la PC; Docker Compose la arma internamente |
| `RECOLECCION_TOKEN` | Opcional | Token que protege `POST /api/examenes/recolectar` y `POST /api/conocimiento/recalibrar` por HTTP |
| `EXAMENES_PDF_DIR` | Opcional | Carpeta local de PDF descargados (`../data/examenes_pdf` en PC; `/srv/data/examenes_pdf` en Docker) |
| `PROGRAMADOR_ACTIVO` | Opcional | Activa el programador interno de FastAPI (`true` por defecto; reemplaza a n8n) |
| `RECOLECCION_MESES` / `RECOLECCION_CADA_DIAS` | Opcional | Meses (`12,1,2,6,7,8`) y frecuencia en días (`7`) del scraping automático |
| `RECALIBRACION_CADA_DIAS` | Opcional | Frecuencia en días (`1`) de recalibración IRT/BKT |
| `JWT_SECRETO` | Sí (auth) | Secreto largo (≥ 32 caracteres) para firmar tokens JWT de sesión |
| `ADMIN_CORREO` / `ADMIN_CONTRASENA` | Para admin | Credenciales iniciales para crear la cuenta administradora con `pnpm run admin:crear` |

> `.env` **nunca** se sube a Git (está en `.gitignore`). Puedes generar tokens seguros con:
> `python -c "import secrets; print(secrets.token_urlsafe(32))"`

### 4.2 Levantar servicios y verificar puertos
```bash
docker compose up -d --build
```
Esto levanta **`postgres`** → **`api`** (que aplica Alembic `upgrade head` y activa el programador interno al arrancar).

| Servicio | URL / Puerto | Propósito |
|---|---|---|
| **API FastAPI** | <http://localhost:8800/api/health> | Healthcheck (`{"estado":"ok"}`) y programador interno |
| **Swagger / OpenAPI** | <http://localhost:8800/docs> | Documentación interactiva de endpoints |
| **PostgreSQL 16** | `localhost:5432` | Base de datos relacional del servidor |

> **Nota sobre puertos en Windows:** Hyper-V/Windows suele reservar el rango `7966–8065` (que incluye `8000` y `8025`). Por eso la API expone **`8800`**. Esos rangos cambian al reiniciar; revísalos con `netsh interface ipv4 show excludedportrange protocol=tcp`.

### 4.3 Crear cuenta administradora (opcional)
```bash
# Crear cuenta administradora definida en .env
pnpm run admin:crear
```

---

## 🏗️ 5. Arquitectura Cliente–Servidor (Diagramas)

Prepion sigue una arquitectura **offline-first híbrida**: el celular ejecuta la práctica, el algoritmo **FSRS** y el cálculo local **BKT** sin conexión; el servidor **FastAPI + PostgreSQL** centraliza cuentas, banco oficial, sincronización en lote, programador interno y recalibración **IRT** del modelo de conocimiento.

### 5.1 Vista general Cliente–Servidor e Infraestructura Docker

```mermaid
flowchart LR
    subgraph Cliente["📱 Cliente Móvil (Flutter · Android / iOS)"]
        UI["UI por Features<br/>(Inicio, Práctica, Progreso, Config, Cuentas)"]
        FSRS["Motor FSRS + BKT Local"]
        DRIFT[("SQLite / Drift v5<br/>(Banco + Tarjetas + Colas Sync/Reportes)")]
        NOTIF["Notificaciones Locales<br/>(Recordatorio diario offline)"]
        UI --> FSRS --> DRIFT
        UI --> NOTIF
    end

    subgraph Docker["🐳 Servidor Local / Demo (Docker Compose)"]
        API["FastAPI (:8800)<br/>Hexagonal + Programador interno"]
        PG[("PostgreSQL 16 (:5432)<br/>9 tablas · Alembic")]
        ML["Contenedor ML (perfil bajo demanda)<br/>PyMuPDF · girth · numpy"]

        API <--> PG
        ML -->|"CLI publicar / calibrar"| PG
    end

    EXT["🌐 Portal SAGAA FCyT (UMSS)<br/>sagaa.fcyt.umss.edu.bo"]

    Cliente <-->|"HTTP /api/* (JSON camelCase + JWT)"| API
    API -->|"Scraping PDFs (con validación SSRF)"| EXT
```

### 5.2 Capas internas: Backend Hexagonal vs. App por Features

```mermaid
flowchart TB
    subgraph Back["⚙️ Backend FastAPI (Hexagonal + Features)"]
        direction LR
        B_INF["infrastructure/<br/>routers HTTP · repositorios SQL · CLI · adaptadores"]
        B_APP["application/<br/>use_cases/ · dto/"]
        B_DOM["domain/<br/>entidades · reglas · errores · puertos"]
        B_INF --> B_APP --> B_DOM
    end

    subgraph Front["📱 App Flutter (Clean por Features)"]
        direction LR
        F_PRE["presentation/<br/>pages/ · widgets/ · providers/ (Riverpod)"]
        F_DAT["data/<br/>repositorios · fuentes locales/remotas"]
        F_DOM["domain/<br/>entidades · FSRS · BKT (Dart puro)"]
        F_PRE --> F_DOM
        F_DAT --> F_DOM
    end
```

---

## 🗄️ 6. Diseño de Bases de Datos (Servidor y Móvil)

### 6.1 Base de datos del Servidor — PostgreSQL 16 (8 tablas, Alembic)

```mermaid
erDiagram
    usuarios {
        uuid id PK
        string correo UK
        string hash_contrasena
        string codigo_recuperacion_hash
        string rol
        boolean es_anonimo
        datetime creado_en
        datetime actualizado_en
    }
    examenes {
        uuid id PK
        string gestion
        string tipo
        string archivo UK
        datetime creado_en
        datetime actualizado_en
    }
    temas {
        uuid id PK
        string materia
        string nombre
        datetime creado_en
        datetime actualizado_en
    }
    preguntas {
        uuid id PK
        uuid examen_id FK
        uuid tema_id FK
        string codigo
        text enunciado
        json opciones
        string respuesta
        text explicacion
        string ruta_imagen
        string fuente
        float dificultad_irt
        string estado
        datetime creado_en
        datetime actualizado_en
    }
    banco_versiones {
        uuid id PK
        int version UK
        int cantidad_preguntas
        json contenido
        datetime publicada_en
        datetime creado_en
        datetime actualizado_en
    }
    respuestas {
        uuid id_evento PK
        uuid usuario_id FK
        uuid pregunta_id FK
        boolean es_correcta
        string opcion_elegida
        int tiempo_ms
        int calificacion_fsrs
        datetime respondida_en
        datetime creado_en
        datetime actualizado_en
    }
    paquetes_conocimiento {
        uuid id PK
        int version UK
        string origen
        int cantidad_usuarios
        json contenido
        datetime generado_en
        datetime creado_en
        datetime actualizado_en
    }
    reportes {
        uuid id PK
        uuid usuario_id FK
        uuid pregunta_id FK
        string motivo
        text comentario
        string estado
        datetime creado_en
        datetime actualizado_en
    }

    examenes ||--o{ preguntas : "contiene"
    temas ||--o{ preguntas : "clasifica"
    usuarios ||--o{ respuestas : "registra"
    preguntas ||--o{ respuestas : "recibe"
    usuarios ||--o{ reportes : "envia"
    preguntas ||--o{ reportes : "es reportada"
```

### 6.2 Base de datos Local del Móvil — SQLite / Drift (`schemaVersion = 4`, 6 tablas)

```mermaid
erDiagram
    examenes {
        text id PK
        text gestion
        text tipo
        text archivo
    }
    temas {
        text id PK
        text materia
        text nombre
    }
    preguntas {
        text id PK
        text examen_id FK
        text tema_id FK
        text codigo
        text enunciado
        text opciones_json
        text respuesta
        text explicacion
        text ruta_imagen
        text fuente
    }
    tarjetas_fsrs {
        text pregunta_id PK
        int estado
        real estabilidad
        real dificultad
        int reps
        int lapsos
        datetime vencimiento
        datetime ultimo_repaso
    }
    respuestas_locales {
        text id_evento PK
        text pregunta_id FK
        boolean es_correcta
        text opcion_elegida
        int tiempo_ms
        int calificacion_fsrs
        text modo
        datetime respondida_en
        boolean sincronizada
    }
    cola_sincronizacion {
        text id_evento PK
        text tipo_evento
        text payload_json
        int intentos
        datetime creado_en
    }

    examenes ||--o{ preguntas : "incluye"
    temas ||--o{ preguntas : "agrupa"
    preguntas ||--o| tarjetas_fsrs : "planifica repaso"
    preguntas ||--o{ respuestas_locales : "registra intento"
```

---

## 🔄 7. Flujos del Sistema: App Móvil, Programador Interno y ML

### 7.1 Flujo del Estudiante en la App (Offline-First + Sync)

```mermaid
flowchart TD
    A["Abrir App"] --> B{"¿Onboarding<br/>completado?"}
    B -- "No" --> C["Onboarding: meta diaria,<br/>fecha examen y hora"]
    C --> D["Inicio (Dashboard)"]
    B -- "Sí" --> D

    D --> E["Práctica Diaria (FSRS)<br/>Vencidas + nuevas ordenadas por IRT"]
    D --> F["Práctica Libre<br/>por materia y tema"]
    D --> G["Panel de Progreso (BKT)<br/>Nivel Bajo/Medio/Alto + gráfico + temas a reforzar"]
    D --> H["Ajustes y Cuentas<br/>Recordatorio local + login/recuperación"]

    E --> I["Guardar respuesta local<br/>y actualizar Tarjeta FSRS"]
    F --> I
    I --> J{"¿Hay conexión?"}
    J -- "No" --> K["Encolar en cola_sincronizacion"]
    J -- "Sí" --> L["POST /api/sincronizacion/lote<br/>+ GET /api/paquetes-conocimiento/actual"]
```

### 7.2 Pipeline de Datos, Scraping y Recalibración ML

```mermaid
flowchart LR
    P1["1. Portal SAGAA FCyT<br/>(PDFs oficiales)"] -->|"Programador interno / POST /api/examenes/recolectar"| P2["2. Descarga segura<br/>data/examenes_pdf/"]
    P2 -->|"CLI extraer (PyMuPDF)"| P3["3. Borrador CSV +<br/>imágenes PNG fórmulas"]
    P3 -->|"Curación manual<br/>(doble verificación)"| P4["4. CSV estado=publicada"]
    P4 -->|"CLI exportar / publicar"| P5["5. banco_semilla.json<br/>+ PostgreSQL banco_versiones"]
    P5 -->|"Programador interno / POST /api/conocimiento/recalibrar<br/>(IRT Rasch 1PL + BKT)"| P6["6. Paquete Conocimiento<br/>GET /api/paquetes-conocimiento/actual"]
```

---

## 📁 8. Estructura del monorepo

```text
Prepion/
├── .agents/                     Skills y agentes IA compartidos por el equipo (Antigravity / Codex)
│   ├── skills/                  ub-mode, flutter-*, python-review, fastapi-review, security-scan, tdd-workflow...
│   └── agents/                  flutter-reviewer, python-reviewer, fastapi-reviewer, security-reviewer...
├── app/                         App móvil en Flutter (ver app/README.md)
│   ├── lib/
│   │   ├── main.dart            Arranque: ProviderScope + sobrescrituras + notificaciones
│   │   ├── app/                 prepion_app.dart, router.dart, theme.dart, integracion_preferencias.dart
│   │   ├── shared/              config/, network/ (Dio), database/ (Drift v5), notifications/
│   │   └── features/            inicio · configuracion · practica · progreso · conocimiento · cuentas · sincronizacion · reportes
│   ├── assets/datos/            banco_semilla.json y parametros_conocimiento.json embebidos
│   ├── assets/imagenes/         Fórmulas y gráficos recortados de exámenes reales
│   └── test/                    Espejo de lib/
├── backend/                     API en FastAPI + PostgreSQL + ML (ver backend/README.md)
│   ├── app/
│   │   ├── main.py              create_app(), lifespan del programador y routers /api/*
│   │   ├── core/                config.py, database.py, errors.py (RFC 9457), models.py, programador.py, seguridad.py
│   │   ├── shared/              DominioError, TablaBase (UUID + timestamps)
│   │   └── features/            health · auth · cuentas · configuracion · examenes · preguntas · conocimiento · sincronizacion · reportes · administracion
│   ├── migrations/              Alembic (versions/)
│   └── tests/                   Espejo de app/
├── data/                        PDFs, borradores CSV e imágenes locales (no versionados)
├── docs/                        ESTANDARES.md, HISTORIAS_DE_USUARIO.md, brand_ui_design_system_skill.md
├── scripts/                     dev.mjs (orquestador local) · verificar-cobertura.mjs
├── docker-compose.yml           postgres, api (migra y programa tareas), ml (perfil)
├── package.json                 Scripts pnpm, husky, lint-staged, commitlint, commitizen
├── AGENTS.md                    Reglas obligatorias para agentes de IA
└── .env.example                 Plantilla de variables de entorno
```

---

## 📅 9. Trabajar día a día

| Tarea | Comando |
|---|---|
| Instalación inicial (primera vez) | `pnpm run setup` |
| Encender PostgreSQL + API local | `pnpm run todo:prender` |
| Apagar PostgreSQL + API | `pnpm run todo:apagar` |
| Estado del backend local | `pnpm run backend:estado` |
| Levantar todo en Docker | `docker compose up -d` |
| Ver logs de la API (Docker) | `docker compose logs -f api` |
| Correr la app en emulador | `pnpm run app:emulador` |
| Correr la app en celular físico | `pnpm run app:celular` |
| Compilar APK release | `pnpm run app:apk` |
| Tareas de ML bajo demanda | `docker compose run --rm ml <comando>` |
| Borrar BD local y empezar de cero | `docker compose down -v` *(⚠️ elimina datos locales)* |

---

## ✅ 10. Calidad, pruebas y commits

El repositorio exige calidad automática antes de subir cambios (nunca saltarse los hooks de Git):

| Momento | Qué se ejecuta |
|---|---|
| `git commit` | `lint-staged` formatea/lintea archivos modificados (`ruff` / `dart format`) y `commitlint` valida el mensaje |
| `git push` | `pnpm run check`: formato, lint, tipos (`mypy`, `flutter analyze --fatal-infos`) y pruebas con **cobertura ≥ 80 %** |
| GitHub Actions | CI completa en PR, `develop` y `main`, incluyendo pruebas de migraciones Alembic sobre PostgreSQL |

```bash
# Verificar todo en local antes de subir
pnpm run check

# Commit guiado (Conventional Commits en español y minúsculas)
git add <archivos>
pnpm run commit
```
Alcances permitidos: `app`, `backend`, `ml`, `docker`, `ci`, `docs`, `deps`.

---

## 🤖 11. Agentes y skills de IA incluidos

El repositorio incluye las reglas, skills y agentes configurados para trabajar en Prepion sin que el equipo tenga que instalarlos manualmente. Cualquier herramienta compatible con `AGENTS.md` y `.agents/` (como Antigravity o Codex) los descubre automáticamente al clonar el proyecto:

- **Reglas obligatorias:** [`AGENTS.md`](AGENTS.md) (sin `git commit`/`git push` automáticos, costo cero, desarrollo local, `pnpm run check` obligatorio y secretos solo en `.env`).
- **Skills en [`.agents/skills/`](.agents/skills/):**
  - `ub-mode`: principios de código limpio (Robert C. Martin) para refactors y cambios seguros.
  - `flutter-review`, `flutter-test`, `flutter-build`: revisión, TDD y resolución de builds en `app/`.
  - `python-review`, `fastapi-review`: revisión de código Python/FastAPI en `backend/`.
  - `security-scan`: auditoría de secretos y seguridad (usa `npx ecc-agentshield scan --path .`).
  - `tdd-workflow`, `code-review`, `verification-loop`: flujo TDD, revisión de cambios y verificación previa a entrega.
- **Agentes en [`.agents/agents/`](.agents/agents/):**
  - `flutter-reviewer`, `dart-build-resolver`, `python-reviewer`, `fastapi-reviewer`, `database-reviewer`, `security-reviewer`, `code-reviewer`, `tdd-guide`, `design-system-evaluator`.

> Ningún agente ni skill externo es requisito para compilar, probar o ejecutar Prepion; todo el proyecto funciona de forma independiente con `pnpm run setup` y `pnpm run check`.

---

## 🔧 12. Solución de problemas

| Síntoma | Solución |
|---|---|
| Docker falla en puerto `8000` o `8025` | Windows/Hyper-V reserva puertos (`7966–8065`). Usa **`8800`** (API) |
| `flutter` o `adb` no reconocido en terminal | Cierra y reabre la terminal/editor tras editar el `PATH` |
| APK falla pidiendo NDK `28.2.13676358` o SDK `37` | Instalarlos en Android Studio → *SDK Manager* (ver [3.6](#36-android-studio-y-componentes-del-sdk)) |
| `flutter analyze` falla por paquetes faltantes | Corre `pnpm run setup` o `cd app && flutter pub get` |
| Error `DATABASE_URL` al iniciar backend | Verifica `.env` en la raíz con `cp .env.example .env` |
| `POST /api/examenes/recolectar` responde `503` | Define `RECOLECCION_TOKEN` en `.env` y reinicia la API |

---

## 👥 13. Equipo y Autores

Proyecto desarrollado para la **Hackatón Abstracthon 2026** (Track 02 · Educación) por el equipo **GrandTheftCode**:

| Integrante | GitHub | Áreas principales |
|---|---|---|
| **Willian Andres Almendras Calizaya** | [@WilHacker](https://github.com/WilHacker) | Arquitectura del monorepo, extractor PDF/curación (#1), práctica diaria FSRS (#3), panel BKT/IRT (#6), scraping/n8n |
| **Camilo Baltazar Nogales Fuentes** | [@camilonogales96](https://github.com/camilonogales96) | Onboarding y configuración de metas (#2), design system/tema, recordatorios diarios offline (#4) |
| **Giuliana Quispe Salazar** | [@giulilvsmrk](https://github.com/giulilvsmrk) | Práctica libre por materia y tema (#5) |
| **Alejandro Rayner Illanes** | [@alejandroRaynerIllanes](https://github.com/alejandroRaynerIllanes) | Design system (`brand_ui_design_system_skill.md`), cuentas y autenticación JWT (#7 / #11) |
| **Jhoan Mijael Claure Rodriguez** | [@jhoanclaure](https://github.com/jhoanclaure) | Sincronización bidireccional offline-first (#8) y sistema de reporte de errores (#9) |

---

## 📚 Documentación adicional

- [`backend/README.md`](backend/README.md) — API, endpoints, migraciones Alembic, scraping y pipeline ML
- [`app/README.md`](app/README.md) — App Flutter, Drift v4, compilación APK y paquetes
- [`docs/ESTANDARES.md`](docs/ESTANDARES.md) — Estándares de código, idioma híbrido y arquitectura
- [`docs/HISTORIAS_DE_USUARIO.md`](docs/HISTORIAS_DE_USUARIO.md) — Historias de usuario, contrato API y backlog
