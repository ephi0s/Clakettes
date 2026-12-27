# Code comment guidelines

This guide defines how to comment code in Clakettes. The goal is maintainability: so another person (or you months from now) understands intent, contracts and risks without having to infer them from a diff.

## Languages

The common documents exist in all the languages of the platform. Spanish (Canarian) is canonical:
[ES](../es/COMENTARIOS.md) · [EN](COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Principles

- **Comments are for maintenance.** They are not decoration or a formal per-line requirement.
- **Single language: Spanish.** Code, names and APIs follow their technical conventions; explanatory comments are written in Spanish.
- **Comment the why, not the obvious what.** If the code already says it, the comment is noise.
- **One precise comment beats several vague ones.** An outdated comment is worse than none.
- **Do not comment out dead code.** If it is no longer used, delete it; git history keeps it.

## When to comment

Comment when the information is not evident from reading the code:

- **Intent or business rule:** why this branch, limit or exception exists.
- **Contracts and invariants:** what a function expects, guarantees, and must not break.
- **Security and privacy:** validations, redaction, trust boundaries, token/secret handling.
- **Concurrency and side effects:** queues, retries, idempotency, transactions, race conditions.
- **Compatibility and technical decisions:** workarounds, external formats (RFC, OAuth, ICS), SQLite/MariaDB limits, Flutter/Hive behavior.
- **Real pending work:** only when actionable (`TODO:` with concrete context); avoid vague notes.

## When not to comment

- What a variable, function or test name already expresses.
- Obvious parameters and return values that only repeat the signature.
- Generic headers like "constructor", "getter" or "returns the user".
- Commented-out code kept as backup.
- Generated files (`*.g.dart`, build_runner output): do not edit by hand.

## Style by layer

### Python (backend)

- Use `"""..."""` docstrings for modules, services and public functions when they add contract or context.
- Use `#` for a local non-obvious decision (one or a few lines).
- Prefer short docstrings: first line states the purpose; add detail only for invariants, side effects or external formats.
- Do not translate symbol names, endpoints, JSON fields or RFC/protocol terms.

Good example:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

Avoid:

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Use `///` to document widgets, services and public methods when their use is not obvious.
- Use `//` for a local point decision.
- For widgets, document purpose, visible preconditions and relevant behavior (for example when an action is disabled or where data comes from).
- Keep the style already used in recent models/services: short, in Spanish, contract-oriented.

Good example:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Maintenance

- When changing code, review nearby comments: if behavior changes, the comment must change too.
- If a comment only compensates for a bad name, rename before commenting.
- In reviews, prioritize fixing misleading comments over adding new ones.
- The summarized policy for agents is in [../../AGENTS.md](../../AGENTS.md).

## See also

- [DESARROLLO.md](DESARROLLO.md): code change convention
- [ARQUITECTURA.md](ARQUITECTURA.md): layer and flow context
- [README.md](README.md): documentation index
