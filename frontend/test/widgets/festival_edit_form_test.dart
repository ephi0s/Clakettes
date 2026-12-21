import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:clakettes/l10n/app_localizations.dart';
import 'package:clakettes/models/festival_model.dart';
import 'package:clakettes/widgets/festival_edit_form.dart';

import '../screens/test_helper.dart';

final _festival = Festival(
  id: 1,
  name: 'Sundance',
  description: 'Test festival',
  location: 'Park City',
  isActive: true,
);

Widget _form(GlobalKey<FestivalEditFormState> key) {
  return wrapWithLocalization(
    SingleChildScrollView(
      child: FestivalEditForm(
        key: key,
        festival: _festival,
        images: const [],
        onAddImage: () {},
        onRemoveImage: (_) {},
        l10n: AppLocalizations.test(const Locale('en'), loadTestLocalizations()),
      ),
    ),
  );
}

void main() {
  testWidgets('prefills fields and returns a payload', (tester) async {
    final key = GlobalKey<FestivalEditFormState>();
    await tester.pumpWidget(_form(key));
    await tester.pump();

    expect(find.text('Sundance'), findsOneWidget);
    final payload = key.currentState!.buildPayload();
    expect(payload, isNotNull);
    expect(payload!['name'], 'Sundance');
    expect(payload['is_active'], isTrue);
    expect(payload['location'], 'Park City');
  });

  testWidgets('rejects an empty name', (tester) async {
    final key = GlobalKey<FestivalEditFormState>();
    await tester.pumpWidget(_form(key));
    await tester.pump();

    await tester.enterText(find.byType(TextFormField).first, '');
    await tester.pump();

    expect(key.currentState!.buildPayload(), isNull);
  });
}
