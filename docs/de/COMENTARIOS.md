# Richtlinie für Code-Kommentare

Diese Anleitung legt fest, wie Code in Clakettes kommentiert wird. Ziel ist die Wartbarkeit: Eine andere Person (oder du selbst in einigen Monaten) soll Absicht, Verträge und Risiken verstehen, ohne sie aus einem Diff ableiten zu müssen.

## Sprachen

Die gemeinsamen Dokumente gibt es in allen Plattformsprachen. Spanisch (Kanarisch) ist kanonisch:
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Grundsätze

- **Kommentare dienen der Wartung.** Sie sind keine Dekoration und keine formale Pflicht pro Zeile.
- **Eine Sprache: Spanisch.** Code, Namen und APIs folgen ihren technischen Konventionen; erklärende Kommentare werden auf Spanisch geschrieben.
- **Kommentiere das Warum, nicht das Offensichtliche.** Wenn der Code es schon sagt, ist der Kommentar Rauschen.
- **Ein präziser Kommentar ist besser als mehrere vage.** Ein veralteter Kommentar ist schlimmer als keiner.
- **Keinen toten Code auskommentieren.** Wenn er nicht mehr genutzt wird, löschen; die Git-Historie bewahrt ihn.

## Wann kommentieren

Kommentiere, wenn die Information beim Lesen des Codes nicht offensichtlich ist:

- **Absicht oder Geschäftsregel:** warum dieser Zweig, Grenzwert oder diese Ausnahme existiert.
- **Verträge und Invarianten:** was eine Funktion erwartet, garantiert und nicht brechen darf.
- **Sicherheit und Datenschutz:** Validierungen, Redaktion, Vertrauensgrenzen, Umgang mit Tokens/Secrets.
- **Nebenläufigkeit und Nebenwirkungen:** Warteschlangen, Retries, Idempotenz, Transaktionen, Race Conditions.
- **Kompatibilität und technische Entscheidungen:** Workarounds, externe Formate (RFC, OAuth, ICS), SQLite/MariaDB-Grenzen, Flutter/Hive-Verhalten.
- **Echte offene Arbeit:** nur wenn umsetzbar (`TODO:` mit konkretem Kontext); keine vagen Notizen.

## Wann nicht kommentieren

- Was ein Variablen-, Funktions- oder Testname bereits ausdrückt.
- Offensichtliche Parameter und Rückgabewerte, die nur die Signatur wiederholen.
- Generische Überschriften wie „Konstruktor“, „Getter“ oder „gibt den Benutzer zurück“.
- Auskommentierter Code als Backup.
- Generierte Dateien (`*.g.dart`, build_runner-Ausgabe): nicht manuell bearbeiten.

## Stil je Ebene

### Python (Backend)

- Verwende `"""..."""`-Docstrings für Module, Services und öffentliche Funktionen, wenn sie Vertrag oder Kontext liefern.
- Verwende `#` für eine lokale, nicht offensichtliche Entscheidung (eine oder wenige Zeilen).
- Bevorzuge kurze Docstrings: erste Zeile mit dem Zweck; Details nur bei Invarianten, Nebenwirkungen oder externen Formaten.
- Übersetze keine Symbolnamen, Endpunkte, JSON-Felder oder RFC/Protokoll-Begriffe.

Gutes Beispiel:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

Zu vermeiden:

```python
# incrementa i
i += 1
```

### Dart / Flutter (Frontend)

- Verwende `///` für Widgets, Services und öffentliche Methoden, wenn ihre Nutzung nicht offensichtlich ist.
- Verwende `//` für eine lokale Einzelentscheidung.
- Bei Widgets Zweck, sichtbare Vorbedingungen und relevantes Verhalten dokumentieren (z. B. wann eine Aktion deaktiviert ist oder woher Daten kommen).
- Den Stil der neueren Modelle/Services beibehalten: kurz, auf Spanisch, vertragsorientiert.

Gutes Beispiel:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Wartung

- Bei Codeänderungen nahe Kommentare prüfen: ändert sich das Verhalten, muss sich auch der Kommentar ändern.
- Wenn ein Kommentar nur einen schlechten Namen ausgleicht, zuerst umbenennen.
- In Reviews haben irreführende Kommentare Vorrang vor neuen.
- Die zusammengefasste Richtlinie für Agenten steht in [../../AGENTS.md](../../AGENTS.md).

## Siehe auch

- [DESARROLLO.md](DESARROLLO.md): Konvention für Codeänderungen
- [ARQUITECTURA.md](ARQUITECTURA.md): Kontext zu Schichten und Abläufen
- [README.md](README.md): Dokumentationsindex
