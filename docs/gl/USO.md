# Uso — Clakettes

[ES](../es/USO.md) · [EN](../en/USO.md) · [FR](../fr/USO.md) · [DE](../de/USO.md) · [IT](../it/USO.md) · [CA](../ca/USO.md) · [EU](../eu/USO.md) · [GL](USO.md) · [OC](../oc/USO.md)

## Arranque rápido

| Quero | Comando |
|---|---|
| Todo en local | `.\start.ps1` ou `./start.sh` (Docker se hai, local se non) |
| Só backend / frontend | `-NoFrontend` / `-NoBackend` |
| Probar no navegador de desenvolvemento | por defecto / `-Dev` (ou `-Web` para forzar o modo local) |
| Produción local | `-Final` (build web + serve) |
| Tests | `-TestBackend` / `-TestFrontend` |
| Migracións / con MariaDB | `-Migrate` / `-MariaDB` / `-TestMigration` |
| Parar todo | `-Kill` |
| Instalar dependencias que falten | `-InstallMissing` (Windows: winget + git clone; Linux/macOS: xestor do SO + git clone) |
| Revisar o contorno sen arrancar | `-Check` (doctor: Docker, Python, Flutter, .venv, portos; sae 1 se falta algo) |
| Builds distribuíbles | `-BuildAll` (`tools/build-all.ps1` → `builds/`) |

Sen Docker, o lanzador crea un contorno bare-metal local: detecta Python 3.12+ e Flutter, mostra como instalalos segundo o teu SO e ofrece instalalos con `-InstallMissing` (pregunta antes salvo que vaias co flag).

URLs dev: backend `http://localhost:8000` (Swagger en `/docs`), frontend `http://localhost:3000`.
Se o porto está ocupado reasígnase só (mira `[PUERTO]` na saída).
Admin inicial (só non-prod): `admin` / `setup` — cambiar ao entrar.

## Configuración

| Variable / flag | Onde | Efecto |
|---|---|---|
| `BACKEND_URL` | `--dart-define` ou pantalla de backend na app | URL da API (persiste en SharedPreferences) |
| `DATABASE_URL` | `backend/.env` | `sqlite:///./clakettes.db` (dev; en Docker `./data/clakettes.db`) ou `mariadb+pymysql://…?ssl_ca=…` (prod, TLS obrigatorio) |
| `SECRET_KEY` | env (obrigatoria en `APP_ENV=production`) | Sinatura JWT; default inseguro bloquea o arranque en prod |
| `CORS_ORIGINS` | env | Orixes explícitos en prod (`*` prohibido con credenciais) |
| `APP_ENV` | env | `development` crea admin + `create_all`; `production` esixe Alembic |
| `PUBLIC_BASE_URL` | `backend/.env` | Dominio público do nodo; aparece no manifesto e nos bundles de portabilidade |
| `MTLS_REQUIRED` | env | Obliga a peer mTLS verificado en federación (CN e PEM do certificado) |
| `MTLS_CA_BUNDLE_PATH` | env | CA raíz para validar certificados de clientes federados |
| `MTLS_CLIENT_CERT_PATH`, `MTLS_CLIENT_KEY_PATH` | env | PEM do certificado e clave privada que asinan o manifesto (RSA-SHA256) |
| `TESTING`, `SKIP_AUTO_MIGRATE` | env | `1/true/yes/on`: `TESTING` desactiva os rate limits e a auto-migración; `SKIP_AUTO_MIGRATE` omite só a auto-migración |
| `RATE_LIMITS_DB_PATH` | env | Ruta da BD SQLite de límites (por defecto `backend/rate_limits.db`) |
| `JWT_ISSUER`, `JWT_AUDIENCE`, `ACCESS_TOKEN_EXPIRE_MINUTES` | env | Claims e TTL do JWT de acceso |
| `PAYMENTS_PROVIDER`, `MOCK_WEBHOOK_SECRET`, `MOCK_PAYMENTS_FORCE_FAIL` | env | Pasarela (`mock` por defecto) e segredos do webhook simulado |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `REDSYS_*` | env | Credenciais de pago reais; detalle en [INFRAESTRUCTURA.md](INFRAESTRUCTURA.md) |

**Nota de pagos**: `PAYMENTS_PROVIDER=mock` é o valor por defecto (`backend/app/config.py`). Stripe e Redsys NON están operativos ata cablear os seus webhooks (`POST /api/payments/webhook/{stripe,redsys}`); hoxe só funciona o simulado. O `confirm` de Redsys devolve sempre `"pending"`.
| `TESTING`, `SKIP_AUTO_MIGRATE` | env | `1/true/yes/on`: `TESTING` desactiva rate limits e auto-migración; `SKIP_AUTO_MIGRATE` omite só a auto-migración |

## Operación

- **Migrar**: `alembic upgrade head` desde `backend/` (Docker: `-Migrate`).
- **Migración automática**: a app migra soa a DB ao arrancar e sela as DB novas coa revisión actual; `SKIP_AUTO_MIGRATE=1` para omitilo (DB xestionadas externamente).
- **SQLite → MariaDB**: `export_sqlite_to_mariadb.py`; volta con `import_mariadb_to_sqlite.py` (detalle en [DATABASE.md](DATABASE.md)).
- **Backups**: SQLite = copiar `*.db`; MariaDB = `mariadb-dump` (volume `db-data` en Docker).
- **Logs**: stdout de uvicorn (tokens DAV xa redactados); erros de API en SnackBar + `debugPrint`.
- **Límites**: corpos ≤10 MB (413 se maior); rate limit con 429 + reintento (global 100/60 s por IP, `/dav` 600/60 s, login 5/300 s, refresh 20/60 s, reset 3/300 s, federación 60/60 s; chat 10/60 s por nodo e usuario). `TESTING` ∈ {1,true,yes,on} desactiva todos os límites.
- **Sen conexión**: a caché Hive garda a procedencia de cada nodo; `reconcile` fusiona ao reconectar e `clearOrigin` descarta un nodo. Se algúns nodos non responden pero o principal si, aparece `DegradedNodesBanner` co recuento e un botón para recargar.
- **Medios**: as rutas `/uploads/...` que devolve a API antepoñense ao servidor activo no cliente (`resolveMediaUrl()`); as URLs `http(s)` úsanse tal cal.
- **Federación**: comproba un nodo terceiro con `python tools/federation_conformance.py <url> [--json]`; a saúde do peering está en `/api/federation/resilience/health` e as métricas p50/p95 en `/metrics`.
- **Portabilidade**: exporta/importa bundles desde `/api/federation/portability/{bundles,imports}` e consulta as redireccións de identidade en `/redirects/{ref}`.

## Roles de usuario

`admin` (todo) → `organizer` (o seu festival: eventos, formularios, comités) → `attendee`/`juror`/etc. (asignados polos organizers; o auto-join só dá `attendee`). Canais: `admin`/`moderator`/`member`; comités con conteo de membros na lista.

## Funcións en desenvolvemento activo

🚧 As seguintes funcións están en desenvolvemento activo e poden cambiar:

- **Perfis sociais**: muros de publicacións (microblogging con Markdown e incrustacións de vídeo e podcast) en perfís de usuario e festival, con fíos de respostas opcionais por publicación e moderación por roles (administradores, xestión do festival, moderadores). Sen reaccións, pegatinas nin GIF por agora.
- **Personalización de perfís**: portada, tagline e ligazóns sociais en usuarios e festivais.
- **Insignias**: desactivadas por defecto; só o equipo administrativo pode activalas (`PUT /api/badges/settings`). As insignias de plataforma outorgánas os administradores; as de mérito de festival (veterano, popular, rol, premio especial), a súa xestión. Cada insignia leva unha imaxe (SVG preferido).
- **Vídeo de curtametraxes**: a subida, o almacenamento e a reprodución de vídeo aínda non están implementados; o plan de traballo está en [`TASKS.md`](../../TASKS.md) e a evolución futura de streaming en [`FUTURE_VIDEO_STREAMING.md`](../../FUTURE_VIDEO_STREAMING.md).

## Notas operativas

- **Votación do xurado**: operativa (puntuación por obra, agregación e anonimato opcional); só admite curtos do festival asignado.

## Ver tamén

- [README.gl.md](../../README.gl.md): descrición xeral do proxecto e acceso rápido
- [HERRAMIENTAS.md](HERRAMIENTAS.md): scripts e comandos de execución
- [ADMINISTRACION.md](ADMINISTRACION.md): administración do despregue e rotación de segredos
- [SEGURIDAD.md](SEGURIDAD.md): checklist e boas prácticas de produción
