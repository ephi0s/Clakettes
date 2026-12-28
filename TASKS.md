# TASKS.md — Pendientes: vídeo y gestión de salas/entradas

## Prioridades por facilidad de implementación

Las etiquetas se aplican a las tareas de implementación pendientes; las decisiones fijadas, el estado detectado y los criterios de aceptación no se etiquetan.

- `P1` — **Fácil** (horas): decisiones/documentación, configuración sobre patrones existentes, exponer en cliente backend ya implementado, ajustes acotados de UI o validaciones que reutilizan infraestructura actual.
- `P2` — **Media** (días): columnas/migración acotada, endpoints nuevos con permisos, abstracciones y adaptador local, integración backend↔frontend, UI con estados, ajustes de despliegue.
- `P3` — **Difícil** (semanas o estructural): worker de vídeo/ffmpeg, buckets externos, reproductor multiplataforma, invitaciones/RSVP, asistente de configuración con preflight, limpieza de huérfanos y pruebas e2e.

El bloque «Salas, entradas e invitaciones» conserva su **prioridad de negocio**; dentro de él, las tareas se ordenan por facilidad.

## Estado actual

- **Salas y entradas (implementado)**: entidad `Room` reutilizable con CRUD (`/api/rooms/`), `Event.room_id` y detección de conflictos por sala compatible con `venue` textual; operativa admin en frontend (tipos de entrada, reservas, asistentes, check-in, VIP e invitados manuales); ticketing propio integrado con `Payment.reservation_id`, importe calculado en servidor, contadores de `EventTicketType` y acreditación por código opaco único. Pendientes: invitaciones RSVP, imagen QR, sesión virtual y modelo fiscal.
- **Vídeo (base detectada)**: `POST /api/uploads/video` guarda en `uploads/videos/` con validación/saneado (`backend/app/routers/uploads.py`, `backend/app/services/media_sanitize_service.py`, montaje `/uploads` en `backend/app/main.py`); `ShortFilm.video_url` existe (`backend/app/models/shortfilm.py`, `backend/app/schemas/shortfilm.py`, `frontend/lib/models/shortfilm_model.dart`); el frontend solo tiene campos de URL de texto (`frontend/lib/screens/create_shortfilm_screen.dart`, `frontend/lib/screens/shortfilm_profile_screen.dart`) y no tiene dependencia de reproductor en `frontend/pubspec.yaml`. Gaps: tokens de acceso, limpieza de huérfanos, worker de procesamiento, bucket externo, volumen Docker para uploads en prod y tests de upload.

## Decisión fijada: alcance de «entrada» (ticketing propio integrado)

- Entrada = `EventAttendee` con `EventTicketType` y `EventSeat` opcional, agrupada en `EventReservation`. La plataforma gestiona venta, cobro, emisión y acreditación; la venta no se delega a herramientas externas.
- Pago: `Payment.reservation_id`, proveedores `mock`/Stripe/Redsys y webhooks existentes; el importe se calcula en backend a partir de `EventTicketType.price` y las plazas de la reserva, nunca desde el cliente.
- Flujo: reserva `pending` → checkout → webhook/confirmación de pago → reserva `confirmed` y asistentes con entitlement → check-in por código opaco único (no id secuencial), con `checked_in_at`.
- Cancelación y reembolso: sincronización de `Payment`, `EventReservation`, `EventAttendee`, contadores y liberación de asientos, con auditoría; el reembolso sigue al proveedor de pago.
- Invitaciones: flujo independiente de la asignación manual VIP (crear, enlace/aceptación RSVP, estado y caducidad), sin cobro obligatorio.
- Bloqueante para producción con cobros reales: definir modelo legal/fiscal de cuotas, impuestos y facturación (ver `FUTURE_VIDEO_STREAMING.md`); en desarrollo usar proveedor `mock`.

---

# A. Salas, entradas e invitaciones (prioridad de negocio)

## P1 — Fácil
- [ ] [P1] No mezclar implementación de streaming en vivo con la operativa base de salas/entradas; mantener dependencias explícitas.

## P2 — Media
- [ ] [P2] Renderizar el código de entrada como imagen QR en frontend (requiere decidir la dependencia; hoy se muestra y copia como texto y se valida por código).

## P3 — Difícil
- [ ] [P3] Completar plantillas de sala reutilizables y la asociación de sesión/evento a una sala + franja horaria (backend listo; falta integración en UI de creación/edición de eventos y vistas de sala).
- [ ] [P3] Diseñar invitaciones como flujo real (crear invitación, envío/enlace de aceptación/RSVP, estado, caducidad), separado de la asignación manual VIP.
- [ ] [P3] Al modelar sesión/sala, dejar lista la asociación a sesión virtual/en vivo (ver `FUTURE_VIDEO_STREAMING.md`: sesiones, entradas online, sala virtual).

---

# B. Vídeo: almacenamiento, procesamiento y reproductor

## Objetivo
Implementar de extremo a extremo la gestión de vídeos de cortometrajes: subida segura, almacenamiento (local/bucket), procesamiento asíncrono (criba, recodificación, marca de agua opcional con `ffmpeg`), control de acceso por tokens/visibilidad, reproductor en frontend y configuración operativa desde admin.

## Decisiones fijadas (según indicación)
- [ ] Acceso a vídeos mediante **tokens de acceso** (no exposición directa/incontrolada de la carpeta).
- [ ] Visibilidad configurable: el vídeo puede hacerse **público** por el creador o por la organización.
- [ ] Procesamiento de binarios en **proceso independiente** con rutina de criba (parámetros), recodificación y marca de agua opcional con `ffmpeg`.
- [ ] Soporte de **bucket externo** (AWS S3, Azure Blob, Cloudflare R2 / S3-compatible).
- [ ] Rutas de almacenamiento definidas en imágenes Docker para gestión en servidor.
- [ ] `ffmpeg` disponible en Docker; arquitectura preparada para ejecución separada/aceleración.
- [ ] Políticas ajustables desde **panel de administración** (backend + reflejo en frontend).

## P1 — Fácil (quick wins, sin infra nueva)
- [ ] [P1] Definir estrategia para `video_url` existente: compatibilidad temporal (URL externa/legada) + migración progresiva al nuevo esquema; mantener campo URL externa etiquetado en UI.
- [ ] [P1] Añadir configuración en `backend/app/config.py` / `.env.example` y actualizar notas de despliegue sin incluir secretos: ruta base media, backend de storage, credenciales/bucket, TTL de token, límites (tamaño/duración/resolución/bitrate), formatos admitidos, preset ffmpeg, marca de agua, modo de procesamiento.
- [ ] [P1] Definir políticas por defecto seguras (privado por defecto, límites conservadores, tipos permitidos explícitos) y documentar claves de configuración y valores por entorno.
- [ ] [P1] Registrar auditoría de cambios de políticas sensibles (quién, cuándo, valor anterior/nuevo) con `AuditService`.
- [ ] [P1] Normalizar manejo de claves/rutas (sin path traversal, nombres seguros, sin colisiones); mantener sanitizado de metadatos y aislamiento de temporales.
- [ ] [P1] Añadir rate limit específico a subidas y emisión de tokens/streaming según riesgo; evitar nombres predecibles y no registrar tokens en logs.
- [ ] [P1] Decisión de despliegue ffmpeg: incluir `ffmpeg` en imagen backend para utilidades básicas/validación ligera y ejecutar el pipeline en **servicio worker separado** (`video-worker`) con la misma base de código/config.
- [ ] [P1] Definir y documentar rutas de volúmenes para media: dev (montaje consistente para `uploads`/media temporal) y prod (volumen persistente, no capa efímera).
- [ ] [P1] Revisar privacidad GDPR: tokens con TTL, acceso mínimo, borrado efectivo al eliminar/reemplazar, trazabilidad de publicación; definir política para URLs externas (validar esquema, no tratarlas como asset interno).
- [ ] [P1] Definir comportamiento offline explícito para binarios (no encolar binario en sync JSON; bloquear subida sin conexión con mensaje claro).
- [ ] [P1] Mostrar estado (`procesando`, `rechazado`, `listo`) y motivo cuando aplique, y póster efectivo (manual o automático) antes de reproducir en la ficha del cortometraje.
- [ ] [P1] Elegir librería de reproductor compatible con web/desktop/móvil (evaluar `media_kit`/`video_player` según soporte real del proyecto).
- [ ] [P1] Localización ARB: añadir claves nuevas en todos los idiomas (`frontend/assets/l10n/`) y mantener paridad.
- [ ] [P1] No exponer secretos de bucket completos en UI ni en frontend; mostrar solo estado «configurado» y permitir rotación/actualización segura.
- [ ] [P1] Definir en backend el estado de setup (`setup_completed` o equivalente) persistido en BD/configuración con `AppSetting`, como fuente de verdad.
- [ ] [P1] Regenerar `API` generada (`python tools/gen_api.py --all`) cuando cambien endpoints/contratos; ejecutar la puerta de calidad (`ruff check . && ruff format --check .`, `pytest`, `flutter analyze`, `flutter test`).

## P2 — Media (días, migración acotada o coordinación backend/frontend)
- [ ] [P2] Diseñar modelo de estado de vídeo (mínimo): `pending_upload` / `uploaded` / `processing` / `ready` / `rejected` / `failed`, más motivo de rechazo/error.
- [ ] [P2] Añadir campos de visibilidad/publicación: `video_visibility` (`private|public`) y auditoría de quién lo cambió (`creator`/organización) según permisos existentes.
- [ ] [P2] Añadir soporte de póster/miniatura del vídeo: `poster_url` (o asset asociado) subido manualmente por cineasta/concursante.
- [ ] [P2] Crear migración Alembic (compatible SQLite/MariaDB) y actualizar modelos/schemas (`backend/app/models/`, `backend/app/schemas/`, `app.enums` si aplica).
- [ ] [P2] Exponer API admin para leer/actualizar políticas de vídeo (validada, con permisos admin/organización).
- [ ] [P2] Crear abstracción de storage (`StorageBackend`): put, get/stream, delete, exists, generar referencia interna; implementar adaptador local con ruta configurable y estructura por entidad (`videos/<shortfilm_id>/<asset_id>/...`).
- [ ] [P2] Asegurar borrado/retención: al reemplazar vídeo o borrar cortometraje, eliminar o marcar para limpieza el objeto antiguo (local/bucket).
- [ ] [P2] Sustituir acceso público directo a binarios por acceso controlado: endpoint de streaming/descarga autorizado y tokens de acceso de corta vida (firmados, con expiración, alcance por vídeo/asset).
- [ ] [P2] Implementar reglas de visibilidad `private` (creador, organización/admin) y `public` (token público de corta vida o modo controlado por política), activables por creador u organización.
- [ ] [P2] Validar permisos en backend para: subir, procesar, ver estado, reproducir, publicar/despublicar, reemplazar, borrar; no filtrar URLs internas/firmadas como identificadores permanentes.
- [ ] [P2] Póster manual: validar, sanear y almacenar como asset asociado; publicación del resultado: mover/copiar al storage definitivo y actualizar estado a `ready` limpiando temporales.
- [ ] [P2] Contratos API: inicio/subida de vídeo (devuelve asset/job en estado inicial), estado de procesamiento (polling/UI), URL/token de reproducción, cambio de visibilidad, póster manual y ajuste de endpoints de shortfilm (estado, póster efectivo, sin rutas internas sensibles).
- [ ] [P2] Servicio en `frontend/lib/services/api_service.dart` para subida con progreso y manejo de errores, consulta de estado y solicitud de token/URL.
- [ ] [P2] UI de crear/editar cortometraje: selector opcional de póster (previsualización, reemplazar/quitar), acción de reemplazar/quitar vídeo y control de visibilidad para creador/organización con permiso.
- [ ] [P2] Pantalla de detalle: integrar reproductor cuando el vídeo esté `ready` y haya URL/token válido; listado de cortometrajes: indicador de «vídeo disponible/procesando» y póster efectivo (sin reproducción en grid).
- [ ] [P2] Backend y frontend admin: endpoints y sección «Vídeo/Media» para habilitar subida, tamaño/duración máximas, formatos/codecs, visibilidad por defecto, quién puede publicar, TTL de token, modo de acceso, storage activo y parámetros de criba (sin secretos en UI).
- [ ] [P2] Actualizar `docker-compose.yml` (dev/prod) con volúmenes/rutas y variables de entorno de vídeo/storage; ajustar proxy/nginx (`client_max_body_size`, timeouts).
- [ ] [P2] Tests frontend (flutter test): modelo/estado de vídeo, UI de subida/estado/visibilidad, reproductor, errores y token expirado.
- [ ] [P2] Documentar en `docs/es/` canónico, réplicas `docs/<idioma>/` y README correspondientes (skill `docs-i18n-sync`): API de vídeo, estados, tokens/visibilidad, configuración admin, storage, Docker/volúmenes, worker ffmpeg/aceleración, límites y troubleshooting.
- [ ] [P2] Exponer endpoints admin para consultar estado de setup y guardar configuración por secciones (idempotente), permitir «omitir por ahora» en pasos no críticos sin activar configuraciones sensibles sin validación, y registrar auditoría de cambios sensibles.

## P3 — Difícil (semanas, nueva infra o subsistema)
- [ ] [P3] Añadir metadatos técnicos del vídeo en BD: storage backend (`local|s3|azure|r2`), key/ruta interna, mime, tamaño, duración, resolución, codec, checksum, tamaño/duración tras transcode, fecha de procesamiento.
- [ ] [P3] Añadir referencia de «vídeo activo» del cortometraje (y conservar histórico si se decide) para reemplazar sin romper enlaces.
- [ ] [P3] Implementar adaptadores de bucket externo (AWS S3, Azure Blob, Cloudflare R2 S3-compatible) seleccionables por configuración; añadir reconciliación/limpieza de huérfanos (dry-run + ejecución) para storage local y bucket.
- [ ] [P3] Arquitectura de worker independiente para vídeo (cola + estados + reintentos con límite/backoff) e ingesta en dos pasos: cuarentena/entrada + encolado, sin marcar «listo» hasta pasar la criba.
- [ ] [P3] Criba con `ffprobe/ffmpeg`: contenedor/codec/streams, duración, resolución, bitrate, fps, tamaño y coherencia real (magic bytes + estructura); rechazar por política con estado `rejected` y motivo.
- [ ] [P3] Recodificación a versión normalizada (MP4 H.264/AAC) según preset, con metadatos técnicos finales; marca de agua opcional de imagen/texto (posición, opacidad, margen) aplicada a la salida.
- [ ] [P3] Póster automático desde un frame representativo como fallback configurable; manejo de fallos (reintentos seguros, timeout, limpieza de temporales, logs estructurados, idempotencia por job/asset).
- [ ] [P3] Endpoint para reemplazar/eliminar vídeo asociado al cortometraje (dispara limpieza de storage).
- [ ] [P3] UI completa de crear/editar cortometraje: selector de archivo, subida con barra/progreso, estado de procesamiento y errores de criba.
- [ ] [P3] Reproductor (widget en `frontend/lib/widgets/`): controles básicos, fullscreen, loading/error, accesibilidad (Semantics/tooltip/teclado), sin autoplay, dispose/controller y refresco de token expirado.
- [ ] [P3] Admin: activación de recodificación y watermark (imagen/posición/opacidad/texto) y estado de salud del procesamiento (worker/ffmpeg/storage).
- [ ] [P3] Añadir servicio `video-worker` (dev/prod), opción de aceleración hardware (`devices`/runtime/GPU passthrough) y healthchecks/observabilidad (cola pendiente, jobs fallidos, último procesado).
- [ ] [P3] Seguimiento de dependencias: actualizar `pillow` cuando exista versión > `13.0.0` que cierre las alertas Dependabot abiertas (#55/#56, `ImageMath`); mantener el uso limitado a sanitizado de imagen (sin `ImageMath` sobre entrada no confiable).
- [ ] [P3] Backend (pytest): upload, criba, rechazo por parámetros, transcode/watermark (mock ffmpeg), tokens TTL/alcance, visibilidad, permisos, reemplazo/borrado limpia storage, adaptadores (mock); e integración manual e2e (subir → procesar → reproducir → publicar/despublicar → reemplazar → borrar → reiniciar y verificar persistencia).
- [ ] [P3] Asistente de primera ejecución en frontend admin (se activa con setup incompleto y accesible desde «Configuración del servidor»), con pasos mínimos (instancia, seguridad, media/vídeo, bucket opcional, resumen) y comprobaciones previas (storage escribible, ffmpeg/ffprobe, credenciales de bucket, emisión/validación de token, parámetros mínimos).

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
