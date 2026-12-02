<div align="center">

<img src="public/logo_prepion.png" alt="Logo de Prepion" width="96" />

# Prepion Web

</div>

Portal web de **Prepion** construido con **React 19 + Vite 6 + TypeScript + Tailwind CSS v4**, configurado con **Axios**, **TanStack Query** y **React Router**.

## Stack

- **UI:** React 19, Tailwind CSS v4, tipografía **Poppins** y paleta oficial definida en [`docs/brand_ui_design_system_skill.md`](../docs/brand_ui_design_system_skill.md).
- **Rutas:** `react-router-dom` (`createBrowserRouter` en `src/app/router.tsx`).
- **Datos y red:** `axios` (`src/shared/api/apiClient.ts`) + `@tanstack/react-query` (`src/shared/api/queryClient.ts`).

## Variables de entorno

Copia `.env.example` a `.env` solo si necesitas apuntar a otra URL de API (por defecto usa `http://localhost:8800/api`):

```bash
cp .env.example .env
```

| Variable | Por defecto | Descripción |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8800/api` | URL base del backend FastAPI |
| `VITE_APK_URL` | vacío | Enlace de descarga del APK; vacío muestra "Próximamente" |

## Panel de administración

`/admin/login` usa la cuenta creada con `pnpm run admin:crear`. El token se guarda en `sessionStorage` (se borra al cerrar la pestaña) y el rol se confirma con `GET /api/auth/yo`. La API debe permitir el origen de la web en `CORS_ORIGENES`.

**Catálogo y curación** (`/admin/examenes`): descarga exámenes uno por uno (con avance y cancelación) y cura cada PDF viéndolo al lado. Solo se publican las preguntas con respuesta marcada; ninguna viene marcada. El borrador se guarda en la pestaña hasta publicarlo.

**Imágenes:** cada pregunta permite subir, previsualizar, reemplazar o quitar su imagen (PNG, JPEG o WebP, máx. 2 MB). Se guardan en `data/imagenes_preguntas/` (carpeta local; en Docker, el volumen `./data`) y la API las sirve en `GET /api/preguntas/imagenes/{nombre}`; la app las baja al sincronizar el banco, así que no hace falta recompilar el APK.

## Guía de uso

`/guia` explica cómo instalar el APK, cómo estudiar 15 minutos al día, cómo funciona sin internet y responde las preguntas frecuentes. Está enlazada desde el encabezado y el pie de la portada. El texto vive en `src/features/guia/logica/contenido.ts` (con pruebas) y repite lo que dice la guía de la app.

## Mini-simulacro público

`/demo` (con botón en la portada) deja a cualquier visitante responder 5 preguntas reales sin cuenta, ver su nota sobre 100 (aprobado desde 51), leer la explicación de cada una y llegar a la descarga de la app. Las preguntas vienen de `GET /api/publico/demo-simulacro`, una por materia cuando se puede. Solo salen preguntas cuya figura el servidor puede mostrar: las figuras empaquetadas en el APK (`assets/...`) no existen en la web.

## Reportes y doble revisión

`/admin/reportes` lista lo que reportan los estudiantes (pendientes, resueltos, descartados): se abre la pregunta, se corrige en el acto (publica una versión nueva del banco) y se cierra el reporte con una nota. `/admin/revisiones` muestra las preguntas sin verificar: una pregunta queda **verificada** cuando **dos personas distintas** la aprueban, y si luego se corrige, las aprobaciones se anulan.

Estas dos secciones las pueden usar los **administradores** y los **revisores**; el resto del panel es solo de administradores. Para dar el rol a una cuenta ya registrada: `pnpm run revisor:asignar correo@ejemplo.com revisor` (con `usuario` se lo quita).

## Ranking público

`/ranking` muestra el Top 10 (semanal o general) desde `GET /api/ranking`: solo alias y cifras, sin correos ni identificadores. Es una ruta pública y no necesita sesión.

## Comandos

Desde la raíz del monorepo:

| Tarea | Comando |
|---|---|
| Instalar dependencias (con el resto del repo) | `pnpm run setup` |
| Levantar servidor de desarrollo (`http://localhost:5173`) | `pnpm run web:dev` |
| Verificar tipos TypeScript | `pnpm run lint:web` |
| Pruebas de la lógica (desde `web/`) | `pnpm run test` |
| Compilar producción (`dist/`) | `pnpm run web:build` |
| Previsualizar build de producción | `pnpm run web:preview` |

## Estructura

```text
web/
├── public/
│   └── logo_prepion.png
├── src/
│   ├── app/
│   │   ├── providers.tsx        QueryClientProvider + RouterProvider
│   │   └── router.tsx           Rutas (/, /guia, /demo, /ranking, /admin/login, /admin, /admin/examenes, curación y 404)
│   ├── features/
│   │   ├── admin/               api/ · logica/ (con pruebas) · components/ · pages/ (login, resumen, catálogo, curación)
│   │   └── landing/pages/       api/ · components/ · pages/LandingPage.tsx
│   ├── shared/
│   │   ├── api/                 apiClient.ts (Axios) · queryClient.ts (TanStack Query) · mensajeDeError.ts
│   │   ├── auth/                sesion.ts (token) · useToken.ts
│   │   ├── config/              env.ts (VITE_API_URL)
│   │   └── pages/               NotFoundPage.tsx
│   ├── index.css                Tailwind v4 + tokens del design system
│   └── main.tsx                 Punto de entrada
├── tests/                       Pruebas con el ejecutor de Node (sin dependencias extra)
├── .env.example
├── package.json
└── vite.config.ts
```
