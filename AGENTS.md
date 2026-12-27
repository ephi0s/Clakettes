# AGENTS.md

## Proyecto

Clakettes — Flutter (Material 3, dark mode) + FastAPI (gestión de festivales de cine). MIT.

## Arquitectura

### Backend (`backend/`)

- Python 3.12+, FastAPI, SQLAlchemy, SQLite (dev) / MariaDB (prod)
- Capas: Routers (`app/routers/`) → Services (`app/services/`) → Models (`app/models/`, con `base.py`) y Schemas (`app/schemas/`). Models y schemas usan `app.enums`
- Entry: `python -m uvicorn app.main:app --reload` (8000); usa `.venv/` si existe
- Auth: JWT (`POST /api/users/login`, Bearer) + refresh token. TTL y rate limits por endpoint en `app/main.py`; `TESTING` ∈ {1,true,yes,on} (helper `app.config.is_testing()`) desactiva límites y auto-migración
- Paginación: `?page=1&size=20`
- Migraciones: automáticas al arrancar (lifespan + sello de DB nuevas; `SKIP_AUTO_MIGRATE=1` para omitir) o manuales con `alembic upgrade head`. `python -m alembic` falla con cwd=backend (la carpeta `alembic/` oculta al paquete): usa `.venv/Scripts/alembic.exe` o la API interna `_alembic_api()`

### Frontend (`frontend/`)

- Flutter web/desktop/Android/iOS/macOS/Linux; restricción de SDK en `pubspec.yaml`
- UI desde `material_ui`/`cupertino_ui`, no desde `package:flutter/material.dart`; los delegates viven en `GlobalMaterialLocalizations.delegates`
- Init: `main()` → `DatabaseService.init()` (boxes Hive) → OfflineCache, SyncQueue, NodeService, ConnectivityMonitor, LocaleService, NotificationService
- Estado: singletons + `setState()` + streams. Hive + SharedPreferences offline
- API: `api_service.dart`, base `http://localhost:8000/api`; override con `--dart-define=BACKEND_URL=...`
- Navegación: NavigationRail (>800px) / NavigationBar (<800px) + Drawer en `main_scaffold.dart`
- Widgets: `reusable_widgets.dart` y el resto en `lib/widgets/`
- i18n: ARB en `frontend/assets/l10n/` con `app_en.arb` como fallback, `app_localizations.dart` manual, paridad en `test/l10n/arb_parity_test.dart`; `LocaleService` detecta el locale del SO y persiste el resuelto
- Code gen Hive: `flutter pub run build_runner build --delete-conflicting-outputs`

## Comandos

### Backend (`cd backend`)

```bash
python -m uvicorn app.main:app --reload
python -m pytest tests/ -x -q --tb=short          # en CI se añade -m "not interop"
ruff check . && ruff format --check .             # line-length 120 (pyproject.toml)
.venv/Scripts/alembic.exe upgrade head
```

### Frontend (`cd frontend`)

```bash
flutter test
flutter analyze
flutter pub run build_runner build --delete-conflicting-outputs
```

### Puerta de calidad

`tools/check.ps1` / `tools/check.sh` es la puerta única: ruff + analyze en modo rápido (`-Quick` / `--quick`), y pytest (`-m "not interop"`) + flutter test en modo completo. Comando `/check` y detalles en `.opencode/commands/check.md`.

## Arranque (`start.ps1` / `start.sh`)

- `--dev` (default) | `--final` | `--web` | `--no-backend` | `--no-frontend` | `--kill`
- `--migrate` | `--mariadb` | `--test-backend` | `--test-frontend` | `--test-migration` | `--test-filter=EXPR`
- `--build` | `--build-all` | `--install-missing`
- Detecta Brave/Chrome para `CHROME_EXECUTABLE`; crea `.venv` y ejecuta `flutter pub get`
- Lanzadores en 65081/65080 por defecto; `docker compose` en 8000/3000 salvo `PORT_BACKEND`/`PORT_FRONTEND`

## Despliegue y CI

- `docker compose --profile prod up -d` → backend + frontend (nginx) + MariaDB; builds distribuidos con `--build-all` (ver `docs/es/HERRAMIENTAS.md`)
- `.github/workflows/ci.yml` y `.gitlab-ci.yml` ejecutan lint, tests y build de Docker; ambos verifican `python tools/gen_api.py --all --check` (las `API.md` deben estar regeneradas)

## Documentación

- Índice por audiencia y documentos canónicos: [docs/es/README.md](docs/es/README.md)
- El español es canónico: cada cambio en `docs/es/X.md` se replica a `docs/<idioma>/X.md`, `README.<lang>.md` y `frontend/README.<lang>.md`. Procedimiento en el skill `docs-i18n-sync` o el comando `/docs-sync`
- Al cambiar código que afecte a docs, actualiza en el mismo cambio endpoints (`python tools/gen_api.py --all`), estructura, flags de arranque, roadmap y `.env.example`
- Usa rutas, símbolos y comandos estables; nunca recuentos de archivos, tests o líneas

## Grafos (`graphify-out/`)

- `graphify query "<pregunta>"` responde sobre arquitectura sin leer archivos
- `graphify . --no-viz --code-only` regenera sin `graph.html` ni API key
- `graphify-out/` está en `.gitignore`

## Reglas de interacción

- Ante cualquier duda, pregunta; no asumas.
- Si el usuario hace una pregunta, responde: no ejecutes la acción implícita salvo que la pida explícitamente.
- Pide confirmación antes de commits, push, cambios de alcance o acciones destructivas.

## Flujo de agente

- Al iniciar: sincroniza con `/git-sync` (`git fetch`, `status`, `pull --ff-only` si hace falta). Si existe `TASKS.md`, léelo y elimina los ítems completados
- Usa `gh` para el repositorio (workflows, runs, PRs, issues); prefiere `gh api` sobre peticiones web o `curl`
- Búsquedas y reemplazos con las herramientas del harness (`grep`/`edit` en OpenCode), no con scripts auxiliares
- Subagentes para búsquedas o lecturas amplias en paralelo, no para todo
- No escribas tokens, correos ni identificadores de cuenta en el repositorio
- Skills en `.agents/skills/`: carga solo el que pida la tarea; su descripción indica cuándo aplica
- Verificación: `/check` antes de terminar. Durante el desarrollo basta `ruff check` / `flutter analyze` y tests puntuales; la completa, al cerrar un área
- Respuesta breve por defecto, con detalle cuando la tarea lo pida. Sin emojis. Código en herramientas (`write`/`edit`), no en el texto de la respuesta. Los comentarios en el código son para mantenimiento: úsalos solo cuando aporten (intención, contratos o invariantes no obvios), en español.
