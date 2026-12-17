import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:clakettes/l10n/app_localizations.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('missing keys fall back to English one by one', () async {
    final l10n = AppLocalizations(const Locale('es'));
    await l10n.load();
    expect(l10n.appTitle, isNotEmpty);

    final unknown = AppLocalizations(const Locale('xx'));
    await unknown.load();
    expect(unknown.appTitle, isNotEmpty);
    expect(unknown.appTitle, isNot('appTitle'));
  });

  test('test factory keeps explicit strings', () {
    final l10n = AppLocalizations.test(const Locale('en'), {'appTitle': 'Clakettes'});
    expect(l10n.appTitle, 'Clakettes');
  });
}
