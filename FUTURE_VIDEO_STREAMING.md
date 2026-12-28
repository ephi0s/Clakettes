# Plan futuro — Streaming de vídeo, anuncios y acceso premium

> Documento de registro para incorporación posterior. No forma parte del MVP de `TASKS.md`.

## Objetivo
Evolucionar la entrega de vídeo hacia un modelo tipo plataforma de streaming para festivales, con monetización (socios/cuotas), inserción de anuncios no evitable y protección reforzada contra descarga no autorizada.

## Ideas registradas

### 1. Socios de festival (acceso premium)
- Sección de socios por festival (usuarios con cuota activa o exentos) para acceder a contenido publicado por los organizadores.
- La cuota funciona como vía de financiación del festival.
- Definir alcance: socio de festival concreto, acceso por catálogo completo o por piezas seleccionadas, vigencia, exenciones (prensa/jurado/invitados/becas), reembolsos/facturación.

### 2. Control de acceso por membresía
- Autorización de reproducción basada en membresía/entitlement + token de acceso.
- Políticas por contenido: gratis / solo socios / pago puntual.
- Mantener el modelo de tokens cortos y URLs firmadas; no exponer rutas internas permanentes.

### 3. Publicidad no evitable
- Los anuncios se insertan dentro del propio flujo de vídeo (no como elementos separados evitables por el cliente).
- Política de composición definida por organización (pre-roll/mid-roll/post-roll).

### 4. Evitar reprocesado al cambiar anuncios (arquitectura objetivo)
- Normalizar vídeos y anuncios al ingresar al servidor a **formatos predefinidos de proyección/reproducción** (codec, resolución, bitrate, fps, audio, timescale, GOP/segmentación).
- Definir **puntos de corte fijos** por contenido; generar clips/segmentos alineados a keyframes.
- No “quemar” anuncios en el máster de contenido.
- Componer el stream al vuelo mediante **manifiesto HLS/DASH por sesión/token** que intercala segmentos de contenido y anuncios (playlist composition / SSAI simple).
- Cambiar anuncios = cambiar reglas/manifiesto, no recodificar la película.

### 5. DRM / reducción de extracción no autorizada
- Objetivo realista: reducir descarga casual/extracción directa (no garantía absoluta frente a captura).
- Fase inicial: tokens cortos, autorización por socio, no descarga directa, watermark opcional por usuario/sesión.
- Fase avanzada: HLS/DASH cifrado + DRM (Widevine/FairPlay/PlayReady, CENC, licencias, player compatible).

### 6. Entradas online para sesiones físicas y virtuales
- Entitlement por sesión/proyección/evento: quién puede acceder, a qué contenido/stream y en qué ventana temporal.
- Evento virtual: la entrada otorga acceso al reproductor/stream durante la sesión.
- Evento físico: la entrada gestiona plaza/aforo y acreditación (p. ej. QR/check-in), compartiendo la entidad de sesión con el evento virtual.
- Reutiliza el modelo de tokens cortos y control de acceso por membresía/entitlement.

### 7. Sala de cine virtual (reproducción sincronizada)
- Watch party de VOD: varios usuarios ven el mismo contenido con estado de sala sincronizado (play/pausa/seek/posición de referencia) mediante canal en tiempo real (WebSocket/SSE); el reproductor cliente ajusta la posición.
- Evento en vivo: emisión asociada a una sesión programada, con acceso condicionado por entrada/entitlement.
- Definir tolerancia de sincronización (p. ej. desfase aceptable respecto a sala física) y reglas de interacción.

### 8. Ingesta y entrega de streaming en vivo
- Ingesta en backend desde emisor/cámara/OBS por RTSP (valorar también RTMP/SRT según el emisor).
- Pipeline backend: ingesta → transcodificación/empaquetado → entrega a clientes.
- Entrega al reproductor por HLS/LL-HLS o DASH (latencia moderada); valorar WebRTC solo si se requiere latencia muy baja por su mayor complejidad operativa.
- Dos modos de integración en frontend:
  - Reproductor propio de la plataforma (mismo reproductor, acceso por token/entrada).
  - Incrustado externo por iframe (Twitch/YouTube/otra plataforma) para eventos públicos o MVP; menor control de acceso y dependencia de terceros.
- La opción de reproductor propio es la coherente cuando la entrada debe limitar el acceso real.

## Requisitos técnicos a prever desde el MVP
- Ingesta con perfiles de codificación normalizados y GOP/segmentos alineados.
- Metadatos de puntos de inserción y duración exacta de segmentos.
- Separación entre asset de contenido, asset de anuncio y manifiesto de reproducción.
- Player compatible con HLS/DASH y refresco de token.
- Auditoría/métricas de reproducción e impresiones de anuncio (si aplica).
- Modelo de sesión/proyección desacoplado del asset de vídeo, para asociar entradas, ventanas de acceso y estado de sala.

## Dependencias / decisiones pendientes
- Modelo legal/fiscal de cuotas y facturación.
- Proveedor/infraestructura DRM (si se adopta).
- Compatibilidad de player en web/desktop/móvil para HLS/DASH + DRM.
- Política de anuncios para socios de pago (con/sin anuncios).
- Coste de almacenamiento por múltiples rendiciones/segmentos.
- Definición del modelo de sesión/proyección/evento y su relación con entradas, contenido y sala.
- Tolerancia de latencia para sincronización sala física/virtual y elección de protocolo de entrega (HLS/LL-HLS/DASH/WebRTC).
- Política de acceso en embeds externos (limitación real de acceso, caducidad, riesgo de filtrado de enlace).
- Infraestructura de ingesta/transcodificación en vivo (capacidad, redundancia, coste).