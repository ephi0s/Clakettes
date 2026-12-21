import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:clakettes/l10n/app_localizations.dart';
import 'package:clakettes/services/api_service.dart';
import 'package:clakettes/widgets/participant_tags_tab.dart';

import '../screens/test_helper.dart';

void main() {
  final l10n = AppLocalizations.test(const Locale('en'), loadTestLocalizations());

  setUp(() async {
    await setupApiTest();
  });

  testWidgets('loads empty tags and offers assignment when managing', (tester) async {
    var requested = false;
    ApiService().client = MockClient((request) async {
      if (request.url.path.contains('/users/7/participant-tags/')) {
        requested = true;
        return http.Response(jsonEncode({'items': [], 'total': 0, 'pages': 0}), 200);
      }
      return http.Response('{}', 200);
    });

    await tester.pumpWidget(wrapWithLocalization(ParticipantTagsTab(
      userId: 7,
      isOwnProfile: false,
      canManageTags: true,
      l10n: l10n,
    )));
    await tester.pump();
    await tester.pump();

    expect(requested, isTrue);
    expect(find.text(l10n.noParticipantTags), findsOneWidget);
    expect(find.text(l10n.assignTag), findsOneWidget);
  });
}
