import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:clakettes/l10n/app_localizations.dart';
import 'package:clakettes/models/user_model.dart';
import 'package:clakettes/widgets/user_edit_form.dart';

import '../screens/test_helper.dart';

final _user = User(
  id: 7,
  username: 'ada',
  fullName: 'Ada Lovelace',
  email: 'ada@example.com',
  isPublic: true,
);

Widget _form(GlobalKey<UserEditFormState> key, {VoidCallback? onSubmit}) {
  return wrapWithLocalization(
    SingleChildScrollView(
      child: UserEditForm(
        key: key,
        user: _user,
        l10n: AppLocalizations.test(const Locale('en'), loadTestLocalizations()),
        onSubmit: onSubmit ?? () {},
      ),
    ),
  );
}

void main() {
  testWidgets('prefills and returns a payload including privacy flags', (tester) async {
    final key = GlobalKey<UserEditFormState>();
    await tester.pumpWidget(_form(key));
    await tester.pump();

    expect(find.text('Ada Lovelace'), findsOneWidget);
    final payload = key.currentState!.buildPayload();
    expect(payload, isNotNull);
    expect(payload!['full_name'], 'Ada Lovelace');
    expect(payload['email'], 'ada@example.com');
    expect(payload['is_public'], isTrue);
  });

  testWidgets('privacy switches are editable inside the form', (tester) async {
    final key = GlobalKey<UserEditFormState>();
    await tester.pumpWidget(_form(key));
    await tester.pump();

    final publicSwitch = find.byType(SwitchListTile).first;
    await tester.ensureVisible(publicSwitch);
    await tester.tap(publicSwitch);
    await tester.pump();

    expect(key.currentState!.buildPayload()!['is_public'], isFalse);
  });

  testWidgets('submitting the last field calls onSubmit', (tester) async {
    var submitted = 0;
    final key = GlobalKey<UserEditFormState>();
    await tester.pumpWidget(_form(key, onSubmit: () => submitted++));
    await tester.pump();

    await tester.enterText(find.byType(TextFormField).last, 'https://example.com');
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pump();

    expect(submitted, 1);
  });
}
