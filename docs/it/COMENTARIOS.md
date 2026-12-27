# Norma di commenti del codice

Questa guida definisce come commentare il codice in Clakettes. L'obiettivo è la manutenibilità: permettere a un'altra persona (o a te tra qualche mese) di capire intenzione, contratti e rischi senza doverli dedurre da un diff.

## Lingue

I documenti comuni esistono in tutte le lingue della piattaforma. Lo spagnolo (canario) è quello canonico:
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Principi

- **I commenti servono alla manutenzione.** Non sono decorazione né un requisito formale per riga.
- **Lingua unica: spagnolo.** Codice, nomi e API seguono le loro convenzioni tecniche; i commenti esplicativi si scrivono in spagnolo.
- **Commenta il perché, non il cosa ovvio.** Se il codice lo dice già, il commento è rumore.
- **Meglio un commento preciso che molti vaghi.** Un commento obsoleto è peggio di nessuno.
- **Non commentare codice morto.** Se non si usa più, eliminalo; la cronologia git lo conserva.

## Quando commentare

Commenta quando l'informazione non è evidente leggendo il codice:

- **Intenzione o regola di business:** perché esiste questo ramo, limite o eccezione.
- **Contratti e invarianti:** cosa si aspetta una funzione, cosa garantisce e cosa non deve rompere.
- **Sicurezza e privacy:** validazioni, redazione, confini di fiducia, gestione di token/secret.
- **Concorrenza ed effetti collaterali:** code, retry, idempotenza, transazioni, race condition.
- **Compatibilità e decisioni tecniche:** workaround, formati esterni (RFC, OAuth, ICS), limiti SQLite/MariaDB, comportamento Flutter/Hive.
- **Lavoro pendente reale:** solo se azionabile (`TODO:` con contesto concreto); evita note vaghe.

## Quando non commentare

- Ciò che il nome di variabile, funzione o test esprime già.
- Parametri e ritorni ovvi che ripetono solo la firma.
- Intestazioni generiche come "costruttore", "getter" o "restituisce l'utente".
- Codice commentato tenuto come backup.
- File generati (`*.g.dart`, output di build_runner): non modificarli a mano.

## Stile per livello

### Python (backend)

- Usa docstring `"""..."""` per moduli, servizi e funzioni pubbliche quando apportano contratto o contesto.
- Usa `#` per una decisione locale non ovvia (una o poche righe).
- Preferisci docstring brevi: prima riga con lo scopo; dettaglio solo per invarianti, effetti collaterali o formati esterni.
- Non tradurre nomi di simboli, endpoint, campi JSON né termini RFC/protocollo.

Esempio buono:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

Da evitare:

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Usa `///` per documentare widget, servizi e metodi pubblici quando il loro uso non è ovvio.
- Usa `//` per una decisione locale puntuale.
- Nei widget documenta scopo, precondizioni visibili e comportamento rilevante (ad esempio quando un'azione è disabilitata o da dove arrivano i dati).
- Mantieni lo stile già usato nei modelli/servizi recenti: breve, in spagnolo, orientato al contratto.

Esempio buono:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Manutenzione

- Quando cambi codice, rivedi i commenti vicini: se cambia il comportamento, deve cambiare anche il commento.
- Se un commento compensa solo un nome sbagliato, rinomina prima di commentare.
- Nelle revisioni, correggere un commento fuorviante ha priorità sull'aggiungerne uno nuovo.
- La politica riassunta per gli agenti è in [../../AGENTS.md](../../AGENTS.md).

## Vedi anche

- [DESARROLLO.md](DESARROLLO.md): convenzione per le modifiche al codice
- [ARQUITECTURA.md](ARQUITECTURA.md): contesto di livelli e flussi
- [README.md](README.md): indice della documentazione
