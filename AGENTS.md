# Reglas para agentes de IA en Prepion

- **Control manual de Git (obligatorio):** ningún agente ejecuta `git commit` ni `git push`. Solo deja los cambios listos en local; el equipo revisa, hace commit y sube a mano.
- **Costo cero:** no agregar APIs, servicios ni hosting que funcionen con créditos o tarjeta.
- **Desarrollo 100 % local:** app, backend y PostgreSQL corren en la computadora del equipo; el despliegue es solo para la demo.
- **Calidad:** antes de dar algo por terminado, correr `pnpm run check` (formato, lint, tipos, pruebas con cobertura ≥ 80 % en backend y app, y pruebas y compilación de la web). Nunca saltarse los hooks de Git.
- **Secretos:** nunca en el código ni en Git; van en `.env` (plantilla en `.env.example`).

- **Estándares obligatorios:** [`docs/ESTANDARES.md`](docs/ESTANDARES.md) — idioma híbrido (dominio en español, técnico en inglés), backend hexagonal + features, app por features, todo lo del servidor en Docker.

## Estructura
- `app/` — App móvil en Flutter (Android; iOS con el mismo código).
- `backend/` — API en FastAPI + PostgreSQL, y scripts de ML/extracción (grupo `ml` de uv).
- `web/` — Página web en React + Vite + TypeScript + Tailwind CSS.
- `docker-compose.yml` — postgres y api (con migraciones y programador interno al arrancar) y ml (perfil `ml`).
- Puertos: en esta PC Windows/Hyper-V reserva rangos de puertos que cambian al reiniciar (ver `netsh interface ipv4 show excludedportrange protocol=tcp`); por eso la API usa **8800**.

## Skills y agentes recomendados para el equipo

Ninguna skill ni agente externo es obligatorio para compilar, probar o correr Prepion (`pnpm run setup` y `pnpm run check` funcionan solos). Si trabajas con un asistente de IA (Antigravity, Claude Code o Codex), instala estas herramientas de forma **local/global** (no subir carpetas `.agents/` al repositorio):

### 1. Instalación rápida

- **Código limpio (`ub-mode` de Robert C. Martin):**
  - Repositorio oficial: <https://github.com/unclebob/ub-mode>
  - Instalación global (Antigravity / Codex): clonar o copiar `SKILL.md` en `~/.gemini/config/skills/ub-mode/SKILL.md` (o con `npx skills add unclebob/ub-mode`).
- **Auditoría de seguridad (`AgentShield`):**
  - No requiere instalación permanente; corre bajo demanda con:
    ```bash
    npx ecc-agentshield scan --path .
    ```
- **Pack de revisión, TDD y arquitectura (ECC — Everything Claude Code):**
  - Repositorio: <https://github.com/affaan-m/everything-claude-code>
  - Instalar de forma global según tu herramienta y activar los perfiles de **Flutter/Dart** y **Python/FastAPI**.

### 2. Qué skill o agente usar en cada tarea

| Área | Skills recomendadas | Agentes recomendados | Cuándo usarlos |
|---|---|---|---|
| Código limpio y refactor | `ub-mode` | `code-reviewer` | Antes de cerrar cambios o simplificar módulos complejos |
| App móvil (`app/`) | `flutter-review`, `flutter-test`, `flutter-build` | `flutter-reviewer`, `dart-build-resolver`, `design-system-evaluator` | Revisar widgets/Riverpod/Drift, corregir builds y validar el design system |
| Backend (`backend/`) | `python-review`, `fastapi-review` | `python-reviewer`, `fastapi-reviewer`, `database-reviewer` | Revisar routers, tipos estrictos, migraciones Alembic y consultas SQL |
| Pruebas y entrega | `tdd-workflow`, `code-review`, `verification-loop` | `tdd-guide` | Escribir pruebas primero y verificar cobertura ≥ 80 % |
| Seguridad | `security-scan` | `security-reviewer` | Auditar secretos, `.env`, autenticación JWT y permisos |
