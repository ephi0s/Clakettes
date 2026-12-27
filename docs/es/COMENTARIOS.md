# Norma de comentarios de código

Esta guía define cómo comentar el código en Clakettes. El objetivo es mejorar el mantenimiento: que otra persona (o tú dentro de meses) entienda la intención, los contratos y los riesgos sin tener que deducirlos del diff.

## Idiomas

Los documentos comunes existen en todas las lenguas de la plataforma. El español (canario) es el canónico:
[ES](COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Principios

- **Los comentarios son para mantenimiento.** No son decoración ni un requisito formal por línea.
- **Idioma único: español.** Código, nombres y API siguen sus convenciones técnicas; los comentarios explicativos se escriben en español.
- **Comenta el porqué, no el qué obvio.** Si el código ya lo dice, el comentario sobra.
- **Mejor un comentario preciso que varios vagos.** Un comentario desactualizado es peor que ninguno.
- **No comentes código muerto.** Si ya no se usa, bórralo; el historial de git lo conserva.

## Cuándo comentar

Comenta cuando la información no sea evidente leyendo el código:

- **Intención o regla de negocio:** por qué existe esta rama, límite o excepción.
- **Contratos e invariantes:** qué espera una función, qué garantiza, qué no debe romperse.
- **Seguridad y privacidad:** validaciones, redacciones, límites de confianza, manejo de tokens/secretos.
- **Concurrencia y efectos secundarios:** colas, reintentos, idempotencia, transacciones, condiciones de carrera.
- **Compatibilidad y decisiones técnicas:** workarounds, formatos externos (RFC, OAuth, ICS), límites de SQLite/MariaDB, comportamiento de Flutter/Hive.
- **Trabajo pendiente real:** solo si es accionable (`TODO:` con contexto concreto); evita notas vagas.

## Cuándo no comentar

- Lo que ya expresa el nombre de una variable, función o test.
- Parámetros y retornos obvios que solo repiten la firma.
- Cabeceras genéricas tipo "constructor", "getter" o "devuelve el usuario".
- Código comentado como copia de seguridad.
- Archivos generados (`*.g.dart`, código de build_runner): no se editan a mano.

## Estilo por capa

### Python (backend)

- Usa docstrings `"""..."""` para módulos, servicios y funciones públicas cuando aporten contrato o contexto.
- Usa `#` para una decisión local no obvia (una o pocas líneas).
- Prefiere docstrings cortos: primera línea con el propósito; detalle solo si hay invariantes, efectos secundarios o formato externo.
- No traduzcas nombres de símbolos, endpoints, campos JSON ni términos de RFC/protocolo.

Ejemplo bueno:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

Ejemplo a evitar:

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Usa `///` para documentar widgets, servicios y métodos públicos cuando su uso no sea obvio.
- Usa `//` para una decisión local puntual.
- En widgets, documenta el propósito, las precondiciones visibles y el comportamiento relevante (por ejemplo, cuándo se deshabilita una acción o de dónde sale un dato).
- Mantén el estilo ya usado en modelos/servicios recientes: breve, en español y orientado al contrato.

Ejemplo bueno:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Mantenimiento

- Al cambiar código, revisa los comentarios cercanos: si la conducta cambia, el comentario también.
- Si un comentario solo compensa un nombre malo, renombra antes de comentar.
- En revisiones, prioriza corregir comentarios engañosos sobre añadir comentarios nuevos.
- La política resumida para agentes está en [../../AGENTS.md](../../AGENTS.md).

## Ver también

- [DESARROLLO.md](DESARROLLO.md): convención de cambios de código
- [ARQUITECTURA.md](ARQUITECTURA.md): contexto de capas y flujos
- [README.md](README.md): índice de documentación
