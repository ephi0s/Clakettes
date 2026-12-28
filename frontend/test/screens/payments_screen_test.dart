import 'dart:convert';

import 'package:clakettes/screens/payments_screen.dart';
import 'package:clakettes/services/api_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'test_helper.dart';

void main() {
  const paymentJson = {
    'id': 31,
    'reservation_id': 11,
    'amount': 30.0,
    'currency': 'EUR',
    'provider': 'mock',
    'status': 'pending',
    'provider_ref': 'mock_abcd1234',
    'created_at': '2026-12-28T10:00:00',
    'updated_at': '2026-12-28T10:00:00',
  };

  testWidgets('checkout uses reservation_id and confirms payment',
      (tester) async {
    await setupApiTest();
    final requests = <http.Request>[];
    bool paid = false;
    final api = ApiService()
      ..setBaseUrl('http://localhost:8000')
      ..setClient(MockClient((request) async {
        requests.add(request);
        final path = request.url.path;
        final method = request.method;
        if (path == '/api/payments/' && method == 'GET') {
          final item = paid ? {...paymentJson, 'status': 'paid'} : paymentJson;
          return http.Response(
              json.encode({
                'items': [item],
                'total': 1,
                'pages': 1
              }),
              200);
        }
        if (path == '/api/payments/checkout' && method == 'POST') {
          return http.Response(json.encode(paymentJson), 201);
        }
        if (path == '/api/payments/31/confirm' && method == 'POST') {
          paid = true;
          return http.Response(
              json.encode({...paymentJson, 'status': 'paid'}), 200);
        }
        return http.Response('{}', 404);
      }));
    addTearDown(api.reset);

    await tester.pumpWidget(
        wrapWithLocalization(const PaymentsScreen(reservationId: 11)));
    await tester.pumpAndSettle();

    expect(find.text('Pay ticket'), findsOneWidget);
    await tester.tap(find.text('Pay ticket'));
    await tester.pumpAndSettle();

    final checkout =
        requests.where((r) => r.url.path == '/api/payments/checkout');
    expect(checkout.length, 1);
    expect(json.decode(checkout.first.body)['reservation_id'], 11);
    expect(
        requests.any((r) => r.url.path == '/api/payments/31/confirm'), isTrue);
    expect(find.text('Reservation confirmed'), findsOneWidget);
    expect(find.text('Pay ticket'), findsNothing);
  });
}
