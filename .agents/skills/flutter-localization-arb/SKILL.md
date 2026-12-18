---
name: flutter-localization-arb
description: Guía experta del sistema i18n manual de Clakettes. Cubre los locales (en,es,fr,de,it,ca,eu,gl,oc), archivos ARB JSON cargados en runtime vía rootBundle, la clase AppLocalizations (manual, sin gen-l10n), claves JSON anidadas para roles/validación, interpolación de parámetros ({param}), el singleton LocaleService con persistencia en SharedPreferences y autodetección del SO. Úsalo al añadir traducciones, crear claves ARB o modificar la lógica i18n.
---
# Flutter Localization (i18n)

## Architecture

Manual ARB-based — no `flutter gen-l10n`, no code generation.

1. **ARB files**: `assets/l10n/app_{lang}.arb` — one file per supported locale (see below)
2. **AppLocalizations**: `lib/l10n/app_localizations.dart` — loads ARB JSON at runtime via `rootBundle.loadString()`
3. **LocaleService**: `lib/services/locale_service.dart` — singleton, persists locale in SharedPreferences, broadcasts via `Stream<Locale>`
4. **MaterialApp**: configured with `localizationsDelegates` and `supportedLocales`

## Supported Locales

`en`, `es`, `fr`, `de`, `it`, `ca`, `eu`, `gl`, `oc`

## Key Patterns

### Loading
```dart
jsonString = await rootBundle.loadString('assets/l10n/app_${locale.languageCode}.arb');
// Fallback to English if file not found
```

### Access
```dart
AppLocalizations.of(context)!.someString
```

### Parameter interpolation
```dart
// ARB: "timeMinutesAgo": "{count} minutes ago"
// Dart: translate('timeMinutesAgo', args: {'count': count.toString()})
```

### Nested keys
- Roles: `getRoleTranslation('admin')` reads `_localizedStrings['roles']['admin']`
- Validation: `getValidationMessage('required')` reads `_localizedStrings['validation']['required']`

## AppLocalizations Class

`lib/l10n/app_localizations.dart`:
- `translate(key, {args})` — core lookup with optional interpolation
- Flat getters: `String get dashboard => translate('dashboard');`
- Parameterized: `String timeMinutesAgo(int count) => translate('timeMinutesAgo', args: {...});`
- `getRoleTranslation(String role)` — nested roles map
- `getValidationMessage(String key)` — nested validation map
- `_AppLocalizationsDelegate` — `isSupported` checks locale code, `load` calls `localizations.load()`

## LocaleService

`lib/services/locale_service.dart`:
- Lazy singleton via `get instance`
- `load()` — reads from SharedPreferences
- `setLocale(Locale)` — persists + broadcasts on stream
- `onLocaleChanged` stream — used by `ClakettesApp` to `setState()`
- `supportedLocales` — Locale objects for each supported locale
- `localeNames` — maps codes to display names

## Adding a New String

1. Add key to all ARB files
2. Add getter in `AppLocalizations` (flat or parameterized)
3. Use: `AppLocalizations.of(context)!.newKey`
