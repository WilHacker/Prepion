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
│   │   └── router.tsx           Rutas (/, /admin/login, /admin, /admin/examenes, curación y 404)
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
