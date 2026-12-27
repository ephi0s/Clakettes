# TASKS.md — Vídeo: almacenamiento, procesamiento y reproductor

## Objetivo
Implementar de extremo a extremo la gestión de vídeos de cortometrajes: subida segura, almacenamiento (local/bucket), procesamiento asíncrono (criba, recodificación, marca de agua), control de acceso por tokens/visibilidad, reproductor en frontend y configuración operativa desde admin.

## Decisiones fijadas (según indicación)
- [ ] Acceso a vídeos mediante **tokens de acceso** (no exposición directa/incontrolada de la carpeta).
- [ ] Visibilidad configurable: el vídeo puede hacerse **público** por el creador o por la organización.
- [ ] Procesamiento de binarios en **proceso independiente** con rutina de criba (parámetros), recodificación y marca de agua opcional con `ffmpeg`.
- [ ] Soporte de **bucket externo** (AWS S3, Azure Blob, Cloudflare R2 / S3-compatible).
- [ ] Rutas de almacenamiento definidas en imágenes Docker para gestión en servidor.
- [ ] `ffmpeg` disponible en Docker; arquitectura preparada para ejecución separada/aceleración.
- [ ] Políticas ajustables desde **panel de administración** (backend + reflejo en frontend).

## Estado actual (base detectada)
- [ ] Backend parcial: `POST /api/uploads/video` guarda en `uploads/videos/` con validación/saneado (`backend/app/routers/uploads.py`, `backend/app/services/media_sanitize_service.py`, montaje `/uploads` en `backend/app/main.py`).
- [ ] Modelo/datos: `ShortFilm.video_url` existe (`backend/app/models/shortfilm.py`, `backend/app/schemas/shortfilm.py`, `frontend/lib/models/shortfilm_model.dart`).
- [ ] Frontend sin reproductor y sin flujo de subida de vídeo (solo campo URL de texto en `frontend/lib/screens/create_shortfilm_screen.dart` y `frontend/lib/screens/shortfilm_profile_screen.dart`; sin deps de player en `frontend/pubspec.yaml`).
- [ ] Gaps: sin tokens de acceso, sin limpieza de huérfanos, sin worker de procesamiento, sin bucket, sin volumen Docker para uploads en prod, sin tests de upload.

## 1. Modelo de datos y migraciones (backend)
- [ ] Diseñar modelo de estado de vídeo (mínimo): `pending_upload` / `uploaded` / `processing` / `ready` / `rejected` / `failed`, más motivo de rechazo/error.
- [ ] Añadir metadatos técnicos del vídeo (almacenados en BD): storage backend (`local|s3|azure|r2`), key/ruta interna, mime, tamaño, duración, resolución, codec, checksum, tamaño/duración tras transcode, fecha de procesamiento.
- [ ] Añadir campos de visibilidad/publicación: `video_visibility` (p. ej. `private|public`) y auditoría de quién lo cambió (`creator`/organización) según permisos existentes.
- [ ] Añadir soporte de póster/miniatura del vídeo: `poster_url` (o asset asociado) subido manualmente por cineasta/concursante; si no se aporta, permitir generación automática en el worker.
- [ ] Añadir referencia de “vídeo activo” del cortometraje (y conservar histórico si se decide) para poder reemplazar sin romper enlaces.
- [ ] Crear migración Alembic (compatible SQLite/MariaDB) y actualizar modelos/schemas (`backend/app/models/`, `backend/app/schemas/`, `app.enums` si aplica).
- [ ] Definir estrategia para `video_url` existente: compatibilidad temporal (URL externa/legada) + migración progresiva al nuevo esquema.

## 2. Configuración y políticas (backend + admin)
- [ ] Añadir configuración en `backend/app/config.py` / `.env.example`: ruta base media, backend de storage, credenciales/bucket, TTL de token, límites (tamaño/duración/resolución/bitrate), formatos admitidos, preset ffmpeg, marca de agua, modo de procesamiento.
- [ ] Definir políticas por defecto seguras (privado por defecto, límites conservadores, tipos permitidos explícitos).
- [ ] Exponer API admin para leer/actualizar políticas de vídeo (validada, con permisos admin/organización según modelo actual).
- [ ] Registrar auditoría de cambios de políticas sensibles (quién, cuándo, valor anterior/nuevo) si encaja con el sistema actual.
- [ ] Documentar claves de configuración y valores por entorno.

## 3. Almacenamiento (local + buckets)
- [ ] Crear abstracción de storage (`StorageBackend`) con operaciones: put, get/stream, delete, exists, generar referencia interna; implementación local primero.
- [ ] Implementar adaptador local con ruta configurable (no hardcodear `uploads/`), estructura por entidad (`videos/<shortfilm_id>/<asset_id>/...`).
- [ ] Implementar adaptadores de bucket externo: AWS S3, Azure Blob, Cloudflare R2 (S3-compatible); selección por configuración.
- [ ] Normalizar manejo de claves/rutas (sin path traversal, nombres seguros, sin colisiones).
- [ ] Asegurar borrado/retención: al reemplazar vídeo o borrar cortometraje, eliminar o marcar para limpieza el objeto antiguo (local/bucket).
- [ ] Añadir tarea de reconciliación/limpieza de huérfanos (dry-run + ejecución) para storage local y bucket.

## 4. Control de acceso, tokens y visibilidad
- [ ] Sustituir acceso público directo a binarios por acceso controlado:
  - [ ] Endpoint de streaming/descarga autorizado que valide permisos o token.
  - [ ] Tokens de acceso de corta vida (firmados, con expiración, alcance por vídeo/asset, no reutilizables fuera de ventana).
- [ ] Implementar reglas de visibilidad:
  - [ ] `private`: solo usuarios autorizados (creador, roles de organización/admin con permiso) mediante token/sesión válida.
  - [ ] `public`: accesible para reproducción pública (token público de corta vida o modo público controlado por política), activable por creador u organización.
- [ ] Validar permisos en backend para: subir, procesar, ver estado, reproducir, publicar/despublicar, reemplazar, borrar.
- [ ] Asegurar que URLs internas/firmadas no se filtren como identificadores permanentes; el frontend debe solicitar URL/token de reproducción vigente.
- [ ] Añadir rate limit específico a endpoints de emisión de token/streaming según riesgo.

## 5. Pipeline de procesamiento asíncrono (ffmpeg)
- [ ] Definir arquitectura de worker independiente para vídeo (cola + estados + reintentos con límite/backoff).
- [ ] Implementar ingesta en dos pasos: subida de binario a zona de cuarentena/entrada + encolado de job de procesamiento; no marcar como “listo” hasta pasar la criba.
- [ ] Criba (validación técnica) con `ffprobe/ffmpeg`:
  - [ ] Verificar contenedor/codec/streams, duración, resolución, bitrate, fps, tamaño y coherencia real del archivo.
  - [ ] Rechazar contenido que no cumpla parámetros de política (estado `rejected` con motivo).
- [ ] Recodificación:
  - [ ] Generar versión normalizada (p. ej. MP4 H.264/AAC) según preset configurable.
  - [ ] Generar metadatos técnicos finales (duración/resolución/codec/tamaño).
- [ ] Marca de agua opcional:
  - [ ] Soportar watermark de imagen/texto configurable (posición, opacidad, margen) por política.
  - [ ] Aplicar en salida recodificada cuando esté habilitado.
- [ ] Póster/miniatura:
  - [ ] Si el usuario aporta póster manual, validarlo, sanearlo y almacenarlo como asset asociado.
  - [ ] Si no hay póster manual, generar uno automático desde el vídeo (frame representativo) como fallback configurable.
- [ ] Publicación del resultado:
  - [ ] Mover/copiar asset procesado al storage definitivo (local/bucket).
  - [ ] Actualizar estado a `ready` y limpiar temporales.
- [ ] Manejo de fallos: reintentos seguros, timeout, limpieza de temporales, logs estructurados, idempotencia por job/asset.
- [ ] Decisión de despliegue ffmpeg (recomendada): incluir `ffmpeg` en imagen backend para utilidades básicas/validación ligera y ejecutar el pipeline en **servicio worker separado** (`video-worker`) con la misma base de código/config; permite escalar y habilitar aceleración por hardware (montaje de dispositivo/GPU) sin cargar la API.

## 6. API backend (contratos)
- [ ] Endpoint de inicio/subida de vídeo (autenticado, autorizado) que devuelva asset/job en estado inicial (no reproducción pública inmediata).
- [ ] Endpoint de estado de procesamiento del vídeo (para polling/UI).
- [ ] Endpoint para obtener URL/token de reproducción (resuelve visibilidad/permisos y TTL).
- [ ] Endpoint para cambiar visibilidad (creador/organización) con validación de permisos.
- [ ] Endpoint para subir/reemplazar/quitar póster manual del cortometraje (opcional, autorizado al creador/organización).
- [ ] Endpoint para reemplazar/eliminar vídeo asociado al cortometraje (dispara limpieza de storage).
- [ ] Ajustar endpoints de shortfilm para exponer estado de vídeo, póster efectivo y campos necesarios al frontend (sin exponer rutas internas sensibles).
- [ ] Mantener compatibilidad con `video_url` legado/externo si se decide conservarla.
- [ ] Actualizar OpenAPI/docs API (`python tools/gen_api.py --all` cuando se implemente).

## 7. Frontend (Flutter)
- [ ] Añadir método de servicio para subida de vídeo con progreso y manejo de errores (`frontend/lib/services/api_service.dart`), incluyendo consulta de estado y solicitud de token/URL de reproducción.
- [ ] UI de crear/editar cortometraje (`frontend/lib/screens/create_shortfilm_screen.dart`, `frontend/lib/screens/shortfilm_profile_screen.dart`):
  - [ ] Selector de archivo de vídeo, subida, barra/progreso, estado de procesamiento, errores de criba.
  - [ ] Selector opcional de póster/miniatura aportado por el cineasta/concursante (previsualización, reemplazar/quitar); si no aporta, usar el póster automático cuando exista.
  - [ ] Acción de reemplazar/quitar vídeo.
  - [ ] Control de visibilidad (privado/público) visible solo a creador/organización con permiso.
  - [ ] Mantener campo URL externa solo si se mantiene compatibilidad (etiquetado claramente).
- [ ] Pantalla de detalle:
  - [ ] Mostrar estado (`procesando`, `rechazado`, `listo`) y motivo cuando aplique.
  - [ ] Mostrar póster efectivo (manual o automático) antes de reproducir.
  - [ ] Integrar reproductor cuando el vídeo esté `ready` y haya URL/token válido.
- [ ] Reproductor (nuevo widget en `frontend/lib/widgets/`):
  - [ ] Elegir librería compatible con web/desktop/móvil (evaluar `media_kit`/`video_player` según soporte real del proyecto).
  - [ ] Controles básicos, fullscreen, loading/error, accesibilidad (Semantics/tooltip/teclado), sin autoplay.
  - [ ] Gestión correcta de dispose/controller y refresco de token expirado.
- [ ] Listado de cortometrajes: no reproducir en grid; mostrar indicador de “vídeo disponible/procesando” y usar póster/miniatura efectiva.
- [ ] Localización ARB: añadir claves nuevas en todos los idiomas (`frontend/assets/l10n/`) y mantener paridad.
- [ ] Offline: definir comportamiento explícito para binarios (no encolar binario en sync JSON; bloquear subida sin conexión con mensaje claro o cola de uploads separada en fase posterior).

## 8. Panel de administración (frontend + backend)
- [ ] Backend: endpoints de configuración de políticas de vídeo (lectura/actualización) con validación y permisos admin.
- [ ] Frontend admin: sección “Vídeo/Media” en panel admin para ajustar políticas:
  - [ ] habilitar/deshabilitar subida, tamaño/duración máximas, formatos/codecs permitidos,
  - [ ] visibilidad por defecto y quién puede publicar,
  - [ ] TTL de token y modo de acceso,
  - [ ] storage activo (local/bucket) y parámetros no secretos/estado de configuración,
  - [ ] activación de recodificación y watermark (imagen/posición/opacidad/texto según diseño),
  - [ ] parámetros de criba.
- [ ] No exponer secretos de bucket completos en UI; permitir indicar “configurado”/actualizar credenciales por canal seguro.
- [ ] Mostrar estado de salud del procesamiento (worker/ffmpeg/storage) en admin.

## 9. Docker, despliegue y operaciones
- [ ] Definir y documentar rutas de volúmenes para media:
  - [ ] dev: montaje consistente para `uploads`/media temporal.
  - [ ] prod: volumen persistente para media y temporales de procesamiento (no usar capa efímera).
- [ ] Actualizar `docker-compose.yml` (dev/prod) con volúmenes/rutas y variables de entorno de vídeo/storage.
- [ ] Añadir servicio `video-worker` (perfil dev/prod según necesidad) para procesamiento asíncrono con ffmpeg; API encola y worker consume.
- [ ] Mantener `ffmpeg` en imagen donde se necesite; para worker permitir opción de aceleración hardware (documentar `devices`/runtime/GPU passthrough) sin acoplarla a la API.
- [ ] Ajustar proxy/nginx para tamaño máximo de subida y rutas de streaming si aplica (`client_max_body_size`, timeouts).
- [ ] Añadir healthchecks/observabilidad básica del worker (cola pendiente, jobs fallidos, último procesado).

## 10. Seguridad y cumplimiento
- [ ] Validar magic bytes + estructura real con ffprobe (no confiar en extensión/MIME declarado).
- [ ] Mantener sanitizado de metadatos y aislamiento de temporales.
- [ ] Limitar tasa de subidas/emisión de tokens/streaming.
- [ ] Evitar path traversal y nombres predecibles; no registrar tokens en logs.
- [ ] Revisar privacidad GDPR: tokens con TTL, acceso mínimo, borrado efectivo al eliminar/reemplazar, trazabilidad de publicación.
- [ ] Definir política para URLs externas (si se mantienen): validar esquema y no tratarlas como asset gestionado interno.
- [ ] Seguimiento dependencias: actualizar `pillow` cuando exista versión > `13.0.0` que cierre las alertas Dependabot abiertas (#55/#56, `ImageMath`); mientras tanto, mantener el uso limitado a sanitizado de imagen (sin `ImageMath` sobre entrada no confiable).

## 11. Pruebas y calidad (al implementar)
- [ ] Backend (pytest): upload, criba, rechazo por parámetros, transcode/watermark (mock ffmpeg), tokens TTL/alcance, visibilidad pública/privada, permisos creador/organización, reemplazo/borrado limpia storage, adaptadores local/bucket (mock).
- [ ] Frontend (flutter test): modelo/estado de vídeo, UI de subida/estado/visibilidad, reproductor (widget), manejo de errores/token expirado.
- [ ] Integración manual e2e: subir → procesar → reproducir → publicar/despublicar → reemplazar → borrar → reiniciar contenedor/servicio y verificar persistencia.
- [ ] Puerta de calidad: `ruff check . && ruff format --check .`, `python -m pytest tests/ -x -q --tb=short`, `flutter analyze`, `flutter test`.

## 12. Documentación (mismo cambio de implementación)
- [ ] Actualizar `docs/es/` canónico y réplicas `docs/<idioma>/` + README correspondientes (skill `docs-i18n-sync`).
- [ ] Documentar: API de vídeo, estados, tokens/visibilidad, configuración admin, storage local/bucket, rutas Docker/volúmenes, worker ffmpeg/aceleración, límites y troubleshooting.
- [ ] Regenerar `API` generada si cambian endpoints/contratos.
- [ ] Actualizar `.env.example` y notas de despliegue sin incluir secretos.

## 13. Asistente de primera ejecución / configuración del servidor (admin)
- [ ] Definir en backend el estado de setup (`setup_completed` o equivalente) persistido en BD/configuración, como fuente de verdad (no solo estado local del cliente).
- [ ] Exponer endpoints admin para consultar estado de setup y guardar configuración por secciones (idempotente, reejecutable desde panel).
- [ ] Crear wizard en frontend admin que se active al iniciar sesión de administrador cuando el setup esté incompleto; también accesible desde “Configuración del servidor”.
- [ ] Incluir pasos mínimos: instancia (`PUBLIC_BASE_URL`/entorno), seguridad básica, media/vídeo (storage, rutas/volumen, tokens, visibilidad por defecto, límites, criba/transcode/watermark, ffmpeg/worker), bucket externo opcional, resumen.
- [ ] Añadir comprobaciones previas (preflight): storage escribible, ffmpeg/ffprobe disponible, credenciales de bucket válidas, emisión/validación de token, parámetros mínimos correctos.
- [ ] Permitir “omitir por ahora” en pasos no críticos; no permitir activar configuraciones sensibles sin validación (p. ej. bucket o vídeo público).
- [ ] No exponer secretos en frontend; mostrar solo estado “configurado” y permitir rotación/actualización segura.
- [ ] Registrar auditoría de cambios de configuración sensible y mantener acceso restringido a admin/rol autorizado.

## Orden recomendado de ejecución
- [ ] Fase A: modelo/config/storage local + tokens/visibilidad (backend).
- [ ] Fase B: worker de criba/transcode/watermark + estados.
- [ ] Fase C: API frontend + UI subida/estado/admin.
- [ ] Fase D: reproductor + pulido UX/accesibilidad.
- [ ] Fase E: adaptadores bucket + hardening Docker/ops + docs/tests finales.
- [ ] Fase F (transversal): asistente de primera ejecución/configuración admin y comprobaciones preflight (puede avanzarse en paralelo desde Fase A).

## Criterios de aceptación
- [ ] Un usuario autorizado puede subir un vídeo; el binario no se publica sin pasar criba/procesado.
- [ ] El vídeo procesado se reproduce en la ficha del cortometraje con controles funcionales.
- [ ] El cineasta/concursante puede aportar un póster manual opcional; si no, el sistema usa un póster automático/fallback definido.
- [ ] Los vídeos privados solo son accesibles con token/permiso válido; los públicos son reproducibles según política.
- [ ] Creador/organización puede cambiar visibilidad pública/privada.
- [ ] El sistema soporta storage local y bucket externo configurable.
- [ ] Los archivos persisten correctamente en despliegue Docker (volúmenes/rutas definidas).
- [ ] Las políticas de vídeo se pueden ajustar desde admin y el frontend refleja el comportamiento.
- [ ] El reemplazo/borrado no deja accesos rotos ni fugas de archivos huérfanos.
