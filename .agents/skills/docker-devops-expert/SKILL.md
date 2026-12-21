---
name: docker-devops-expert
description: Guía experta de Docker, CI/CD y despliegue de Clakettes. Cubre perfiles de docker-compose (dev/db/prod), Dockerfiles multi-stage, mapeo de puertos (8000/3000/3306/80), CI de GitHub Actions, CI de GitLab, el script build-all y la detección de CHROME_EXECUTABLE para Flutter web. Úsalo al trabajar con Docker, pipelines CI o flujos de despliegue.
---
# Docker/DevOps Expert

## Docker Compose

`docker-compose.yml` define los perfiles `dev`, `db` y `prod`:

### Dev (default: `docker compose up`)
- `backend` (target: dev): port `${PORT_BACKEND:-8000}:8000`, volume-mounts `./backend:/app`, `backend-data:/app/data`
- `frontend` (target: dev): port `${PORT_FRONTEND:-3000}:3000`, volume-mounts `./frontend:/app`, `depends_on: backend`
- Backend env: `DATABASE_URL` (default `sqlite:///./data/clakettes.db`), `SECRET_KEY` (default `dev-secret-change-in-production`)

### DB (`docker compose --profile db up`)
- MariaDB 11, port `${PORT_DB:-3306}:3306`
- Healthcheck: `healthcheck.sh --connect --innodb_initialized`
- Credentials: user `clakettes_user`, password `clakettes_password`, DB `clakettes_db`

### Prod (`docker compose --profile prod up -d`)
- `backend-prod` (target: prod): connects to MariaDB via `db` hostname, `SECRET_KEY:?error` (required)
- `frontend-prod` (target: prod): nginx on port `${PORT_FRONTEND_PROD:-80}`
- `db`: same MariaDB service, shared across profiles

## Dockerfiles

### Backend (`backend/Dockerfile`)
- Base: `python:3.12-slim-bookworm`
- **dev target**: `uvicorn app.main:app --reload`
- **prod target**: non-root `appuser`, no reload

### Frontend (`frontend/Dockerfile`)
- Base: `ubuntu:24.04`, instala Flutter desde git (versión fijada en el Dockerfile)
- **dev target**: `flutter run -d web-server --web-port 3000 --dart-define=BACKEND_URL=$BACKEND_URL`
- **build target**: `flutter build web --release`
- **prod target**: nginx:alpine serving built web, port 80
- `BACKEND_URL` build arg for all targets

## CI

### GitHub Actions (`.github/workflows/ci.yml`)
- Triggers: push `main`/`develop`, PRs to `main`
- Jobs paralelos: backend (ruff → pytest), frontend (analyze → test) y docker-build (depende de los anteriores, Buildx, caché de capas)

### GitLab CI (`.gitlab-ci.yml`)
- Stages: lint → test → build
- Parallel lint: ruff + flutter analyze
- Parallel test: pytest + flutter test
- Docker build on main only, pushes to GitLab container registry

## Env & Ports

Defaults: Backend 8000, Frontend dev 3000, Frontend prod 80, MariaDB 3306. Scripts find next free port from 60000 if occupied.

Key vars: `PORT_BACKEND`, `PORT_FRONTEND`, `PORT_FRONTEND_PROD`, `PORT_DB`, `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `BACKEND_URL`, `MARIADB_*`.

## CHROME_EXECUTABLE

Auto-detection order: Brave Beta → Brave Stable → Chrome (Program Files, Program Files (x86), Local AppData).
