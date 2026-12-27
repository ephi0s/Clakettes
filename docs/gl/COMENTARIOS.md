# Norma de comentarios de código

Esta guía define como comentar o código en Clakettes. O obxectivo é o mantemento: que outra persoa (ou ti dentro duns meses) entenda a intención, os contratos e os riscos sen ter que deducilos dun diff.

## Idiomas

Os documentos comúns existen en todas as linguas da plataforma. O español (canario) é o canónico:
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Principios

- **Os comentarios son para mantemento.** Non son decoración nin un requisito formal por liña.
- **Idioma único: español.** O código, os nomes e as API seguen as súas convencións técnicas; os comentarios explicativos escríbense en español.
- **Comenta o porqué, non o que obvio.** Se o código xa o di, o comentario sobra.
- **Mellor un comentario preciso que varios vagos.** Un comentario desactualizado é peor que ningún.
- **Non comentes código morto.** Se xa non se usa, bórralo; o historial de git consérvao.

## Cando comentar

Comenta cando a información non sexa evidente lendo o código:

- **Intención ou regra de negocio:** por que existe esta rama, límite ou excepción.
- **Contratos e invariantes:** que espera unha función, que garante e que non debe romper.
- **Seguridade e privacidade:** validacións, redacción, límites de confianza, manexo de tokens/segredos.
- **Concorrencia e efectos secundarios:** colas, reintentos, idempotencia, transaccións, condicións de carreira.
- **Compatibilidade e decisións técnicas:** workarounds, formatos externos (RFC, OAuth, ICS), límites de SQLite/MariaDB, comportamento de Flutter/Hive.
- **Traballo pendente real:** só se é accionable (`TODO:` con contexto concreto); evita notas vagas.

## Cando non comentar

- O que xa expresa o nome dunha variable, función ou test.
- Parámetros e retornos obvios que só repiten a sinatura.
- Cabeceiras xenéricas como "construtor", "getter" ou "devolve o usuario".
- Código comentado como copia de seguridade.
- Ficheiros xerados (`*.g.dart`, saída de build_runner): non se editan a man.

## Estilo por capa

### Python (backend)

- Usa docstrings `"""..."""` para módulos, servizos e funcións públicas cando aporten contrato ou contexto.
- Usa `#` para unha decisión local non obvia (unha ou poucas liñas).
- Prefire docstrings curtas: primeira liña co propósito; detalle só se hai invariantes, efectos secundarios ou formato externo.
- Non traduzas nomes de símbolos, endpoints, campos JSON nin termos de RFC/protocolo.

Exemplo bo:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

A evitar:

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Usa `///` para documentar widgets, servizos e métodos públicos cando o seu uso non sexa obvio.
- Usa `//` para unha decisión local puntual.
- En widgets, documenta o propósito, as precondicións visibles e o comportamento relevante (por exemplo, cando se desactiva unha acción ou de onde saen os datos).
- Mantén o estilo xa usado en modelos/servizos recentes: breve, en español e orientado ao contrato.

Exemplo bo:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Mantemento

- Ao cambiar código, revisa os comentarios próximos: se a conduta cambia, o comentario tamén.
- Se un comentario só compensa un nome malo, renomea antes de comentar.
- Nas revisións, prioriza corrixir comentarios enganosos sobre engadir novos.
- A política resumida para axentes está en [../../AGENTS.md](../../AGENTS.md).

## Ver tamén

- [DESARROLLO.md](DESARROLLO.md): convención de cambios de código
- [ARQUITECTURA.md](ARQUITECTURA.md): contexto de capas e fluxos
- [README.md](README.md): índice de documentación
