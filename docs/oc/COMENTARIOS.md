# Nòrma de comentaris de còdi

Aquesta guida definís cossí comentar lo còdi dins Clakettes. L'objectiu es lo manteniment: qu'una autra persona (o tu dins qualques meses) comprenga l'intencion, los contractes e los risques sens los aver de dedusir d'un diff.

## Lengas

Los documents comuns existisson dins totas las lengas de la plataforma. L'espanhòl (canarian) es lo canonic:
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](COMENTARIOS.md)

## Principis

- **Los comentaris son pel manteniment.** Son pas de decoracion ni una exigéncia formala per linha.
- **Lenga unica: espanhòl.** Lo còdi, los noms e las API seguisson lors convencions tecnicas; los comentaris explicatius s'escrivon en espanhòl.
- **Comenta lo perqué, pas lo qué evident.** Se lo còdi o ditz ja, lo comentari es de sobra.
- **Mai val un comentari precís que mantun de vages.** Un comentari desactualizat es pièger que pas cap.
- **Comentetz pas de còdi mòrt.** Se s'utiliza pas mai, suprimissètz-lo; l'istoric git lo consèrva.

## Quand comentar

Comentatz quand l'informacion es pas evidenta en legissent lo còdi:

- **Intencion o règla de negoci:** perqué existís aquesta branca, limit o excepcion.
- **Contractes e invariants:** çò qu'una foncion espèra, garantís e deu pas copar.
- **Seguretat e vida privada:** validacions, redaccion, limits de confisança, gestion de tokens/secrets.
- **Concurréncia e efièches segondaris:** còas, reensages, idempoténcia, transaccions, condicions de corsa.
- **Compatibilitat e decisions tecnicas:** workarounds, formats extèrnes (RFC, OAuth, ICS), limits de SQLite/MariaDB, comportament de Flutter/Hive.
- **Trabalh pendent vertadièr:** sonque se es accionable (`TODO:` amb contèxte concrèt); evitatz las nòtas vagas.

## Quand comentar pas

- Çò qu'un nom de variabla, foncion o tèst exprimís ja.
- Paramètres e retorns evidents que repetisson sonque la signatura.
- Capdals generics coma "constructor", "getter" o "tòrna l'utilizaire".
- Còdi comentat gardat coma còpia de seguretat.
- Fichièrs generats (`*.g.dart`, sortida de build_runner): los modificatz pas a la man.

## Estil per capa

### Python (backend)

- Utilizatz de docstrings `"""..."""` pels moduls, servicis e foncions publicas quand aportan contracte o contèxte.
- Utilizatz `#` per una decision locala pas evidenta (una o qualques linhas).
- Preferissètz de docstrings cortas: primièra linha amb l'objècte; detalh sonque se i a d'invariants, d'efièches segondaris o de formats extèrnes.
- Tradusètz pas los noms de simbòls, endpoints, camps JSON ni los tèrmes RFC/protocòl.

Bon exemple:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

De evitar:

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Utilizatz `///` per documentar widgets, servicis e metòdes publics quand lor utilizacion es pas evidenta.
- Utilizatz `//` per una decision locala ponctuala.
- Pels widgets, documentatz l'objècte, las precondicions visiblas e lo comportament pertinent (per exemple, quand una accion es desactivada o d'ont venon las donadas).
- Mantengatz l'estil ja utilizat dins los modèls/servicis recents: brèu, en espanhòl, orientat contracte.

Bon exemple:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Manteniment

- En cambiant de còdi, revisatz los comentaris pròches: se lo comportament càmbia, lo comentari tanben.
- Se un comentari compensa sonque un marrit nom, renomenatz abans de comentar.
- Dins las revisions, prioritizatz corregir los comentaris enganaïres abans d'apondre de novèls.
- La politica resumida pels agents es dins [../../AGENTS.md](../../AGENTS.md).

## Veire tanben

- [DESARROLLO.md](DESARROLLO.md): convencion de cambiaments de còdi
- [ARQUITECTURA.md](ARQUITECTURA.md): contèxte de capas e fluxes
- [README.md](README.md): indici de la documentacion
