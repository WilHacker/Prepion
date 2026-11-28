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

## Comandos

Desde la raíz del monorepo:

| Tarea | Comando |
|---|---|
| Instalar dependencias (con el resto del repo) | `pnpm run setup` |
| Levantar servidor de desarrollo (`http://localhost:5173`) | `pnpm run web:dev` |
| Verificar tipos TypeScript | `pnpm run lint:web` |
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
│   │   └── router.tsx           Rutas (/ y 404)
│   ├── features/
│   │   └── landing/pages/       LandingPage.tsx
│   ├── shared/
│   │   ├── api/                 apiClient.ts (Axios) · queryClient.ts (TanStack Query)
│   │   ├── config/              env.ts (VITE_API_URL)
│   │   └── pages/               NotFoundPage.tsx
│   ├── index.css                Tailwind v4 + tokens del design system
│   └── main.tsx                 Punto de entrada
├── .env.example
├── package.json
└── vite.config.ts
```
