import 'dart:convert';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:clakettes/l10n/app_localizations.dart';
import 'package:clakettes/widgets/map_picker.dart';
import '../screens/test_helper.dart';

Widget _buildPicker(http.Client? client) {
  return MaterialApp(
    home: MapPickerScreen(
      l10n: AppLocalizations.test(const Locale('en'), loadTestLocalizations()),
      httpClient: client,
    ),
  );
}

void main() {
  test('parseNominatimResults descarta coordenadas inválidas', () {
    final results = parseNominatimResults(json.decode('''
    [
      {"display_name": "Madrid, Spain", "lat": "40.4", "lon": "-3.7"},
      {"display_name": "NaN, Spain", "lat": "NaN", "lon": "-3.7"},
      {"display_name": "Out of range", "lat": "999", "lon": "0"},
      {"display_name": "No lat", "lon": "0"}
    ]
    '''));
    expect(results, hasLength(1));
    expect(results.single['lat'], 40.4);
    expect(results.single['lon'], -3.7);
  });

  testWidgets('la búsqueda filtra resultados y oculta el indicador', (tester) async {
    String? userAgent;
    final client = MockClient((request) async {
      userAgent = request.headers['User-Agent'];
      return http.Response(
        json.encode([
          {'display_name': 'Madrid, Spain', 'lat': '40.4', 'lon': '-3.7'},
          {'display_name': 'Bad, Spain', 'lat': 'nope', 'lon': '-3.7'},
        ]),
        200,
      );
    });
    await tester.pumpWidget(_buildPicker(client));
    await tester.enterText(find.byType(TextField), 'Madrid');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();

    expect(userAgent, 'Clakettes/1.0');
    expect(find.text('Madrid, Spain'), findsOneWidget);
    expect(find.text('Bad, Spain'), findsNothing);
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('un error de red no deja el indicador activo', (tester) async {
    final client = MockClient((_) async => throw Exception('network down'));
    await tester.pumpWidget(_buildPicker(client));
    await tester.enterText(find.byType(TextField), 'Madrid');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();

    expect(find.byType(CircularProgressIndicator), findsNothing);
    expect(find.text('Madrid, Spain'), findsNothing);
  });
}
