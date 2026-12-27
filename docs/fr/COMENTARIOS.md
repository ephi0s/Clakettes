# Norme de commentaires de code

Ce guide définit comment commenter le code dans Clakettes. L'objectif est la maintenabilité : qu'une autre personne (ou vous dans quelques mois) comprenne l'intention, les contrats et les risques sans devoir les déduire d'un diff.

## Langues

Les documents communs existent dans toutes les langues de la plateforme. L'espagnol (canarien) est la référence canonique :
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](../eu/COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Principes

- **Les commentaires servent à la maintenance.** Ce ne sont pas une décoration ni une exigence formelle par ligne.
- **Langue unique : espagnol.** Le code, les noms et les API suivent leurs conventions techniques ; les commentaires explicatifs sont écrits en espagnol.
- **Commentez le pourquoi, pas le quoi évident.** Si le code le dit déjà, le commentaire est du bruit.
- **Un commentaire précis vaut mieux que plusieurs vagues.** Un commentaire obsolète est pire que rien.
- **Ne commentez pas du code mort.** S'il n'est plus utilisé, supprimez-le ; l'historique git le conserve.

## Quand commenter

Commentez lorsque l'information n'est pas évidente à la lecture du code :

- **Intention ou règle métier :** pourquoi cette branche, limite ou exception existe.
- **Contrats et invariants :** ce qu'une fonction attend, garantit et ne doit pas casser.
- **Sécurité et vie privée :** validations, masquage, frontières de confiance, gestion des jetons/secrets.
- **Concurrence et effets de bord :** files, réessais, idempotence, transactions, conditions de concurrence.
- **Compatibilité et décisions techniques :** contournements, formats externes (RFC, OAuth, ICS), limites SQLite/MariaDB, comportement Flutter/Hive.
- **Travail en attente réel :** seulement s'il est actionnable (`TODO:` avec contexte concret) ; évitez les notes vagues.

## Quand ne pas commenter

- Ce qu'un nom de variable, fonction ou test exprime déjà.
- Les paramètres et retours évidents qui répètent la signature.
- Les en-têtes génériques comme « constructeur », « getter » ou « renvoie l'utilisateur ».
- Le code commenté gardé comme sauvegarde.
- Les fichiers générés (`*.g.dart`, sortie de build_runner) : ne pas éditer à la main.

## Style par couche

### Python (backend)

- Utilisez des docstrings `"""..."""` pour les modules, services et fonctions publiques quand ils apportent un contrat ou du contexte.
- Utilisez `#` pour une décision locale non évidente (une ou quelques lignes).
- Préférez des docstrings courtes : première ligne avec l'objectif ; détail seulement pour les invariants, effets de bord ou formats externes.
- Ne traduisez pas les noms de symboles, endpoints, champs JSON ni les termes RFC/protocole.

Bon exemple :

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

À éviter :

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Utilisez `///` pour documenter widgets, services et méthodes publiques quand leur usage n'est pas évident.
- Utilisez `//` pour une décision locale ponctuelle.
- Pour les widgets, documentez l'objectif, les préconditions visibles et le comportement pertinent (par exemple quand une action est désactivée ou d'où viennent les données).
- Conservez le style déjà utilisé dans les modèles/services récents : bref, en espagnol, orienté contrat.

Bon exemple :

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Maintenance

- Lors d'une modification du code, relisez les commentaires proches : si le comportement change, le commentaire aussi.
- Si un commentaire compense seulement un mauvais nom, renommez avant de commenter.
- En revue, corriger un commentaire trompeur est prioritaire sur l'ajout d'un nouveau.
- La politique résumée pour les agents est dans [../../AGENTS.md](../../AGENTS.md).

## Voir aussi

- [DESARROLLO.md](DESARROLLO.md) : convention de changements de code
- [ARQUITECTURA.md](ARQUITECTURA.md) : contexte des couches et flux
- [README.md](README.md) : index de la documentation
