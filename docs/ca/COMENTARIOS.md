# Norma de comentaris de codi

Aquesta guia defineix com comentar el codi a Clakettes. L'objectiu és el manteniment: que una altra persona (o tu d'aquí uns mesos) entengui la intenció, els contractes i els riscos sense haver de deduir-los d'un diff.

## Idiomes

Els documents comuns existeixen en totes les llengües de la plataforma. L'espanyol (canari) és el canònic:
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Principis

- **Els comentaris són per al manteniment.** No són decoració ni un requisit formal per línia.
- **Idioma únic: espanyol.** El codi, els noms i les API segueixen les seves convencions tècniques; els comentaris explicatius s'escriuen en espanyol.
- **Comenta el perquè, no el què obvi.** Si el codi ja ho diu, el comentari sobra.
- **Millor un comentari precís que diversos de vagues.** Un comentari desactualitzat és pitjor que cap.
- **No comentis codi mort.** Si ja no s'usa, elimina'l; l'historial de git el conserva.

## Quan comentar

Comenta quan la informació no sigui evident llegint el codi:

- **Intenció o regla de negoci:** per què existeix aquesta branca, límit o excepció.
- **Contractes i invariants:** què espera una funció, què garanteix i què no s'ha de trencar.
- **Seguretat i privadesa:** validacions, redacció, límits de confiança, gestió de tokens/secrets.
- **Concurrència i efectes secundaris:** cues, reintents, idempotència, transaccions, condicions de carrera.
- **Compatibilitat i decisions tècniques:** workarounds, formats externs (RFC, OAuth, ICS), límits de SQLite/MariaDB, comportament de Flutter/Hive.
- **Treball pendent real:** només si és accionable (`TODO:` amb context concret); evita notes vagues.

## Quan no comentar

- El que ja expressa el nom d'una variable, funció o test.
- Paràmetres i retorns obvis que només repeteixen la signatura.
- Capçaleres genèriques com "constructor", "getter" o "retorna l'usuari".
- Codi comentat com a còpia de seguretat.
- Fitxers generats (`*.g.dart`, sortida de build_runner): no s'editen a mà.

## Estil per capa

### Python (backend)

- Fes servir docstrings `"""..."""` per a mòduls, serveis i funcions públiques quan aportin contracte o context.
- Fes servir `#` per a una decisió local no òbvia (una o poques línies).
- Prefereix docstrings curts: primera línia amb el propòsit; detall només si hi ha invariants, efectes secundaris o formats externs.
- No tradueixis noms de símbols, endpoints, camps JSON ni termes de RFC/protocol.

Bon exemple:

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

- Fes servir `///` per documentar widgets, serveis i mètodes públics quan el seu ús no sigui obvi.
- Fes servir `//` per a una decisió local puntual.
- En widgets, documenta el propòsit, les precondicions visibles i el comportament rellevant (per exemple, quan una acció es desactiva o d'on surten les dades).
- Mantén l'estil ja usat en models/serveis recents: breu, en espanyol i orientat al contracte.

Bon exemple:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Manteniment

- En canviar codi, revisa els comentaris propers: si la conducta canvia, el comentari també.
- Si un comentari només compensa un nom dolent, reanomena abans de comentar.
- En revisions, prioritza corregir comentaris enganyosos sobre afegir-ne de nous.
- La política resumida per a agents és a [../../AGENTS.md](../../AGENTS.md).

## Vegeu també

- [DESARROLLO.md](DESARROLLO.md): convenció de canvis de codi
- [ARQUITECTURA.md](ARQUITECTURA.md): context de capes i fluxos
- [README.md](README.md): índex de documentació
