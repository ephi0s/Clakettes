import 'dart:convert';

import 'package:clakettes/screens/event_detail_screen.dart';
import 'package:clakettes/services/api_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'test_helper.dart';

void main() {
  const eventJson = {
    'id': 3,
    'festival_id': 1,
    'title': 'Gala',
    'event_type': 'gala',
    'start_date': '2026-12-01T20:00:00',
  };
  const ticketTypeJson = {
    'id': 7,
    'event_id': 3,
    'name': 'General',
    'price': 10.0,
    'capacity': 100,
    'is_active': true,
  };

  testWidgets('shows edit action only for admin or organizer', (tester) async {
    final api = ApiService()
      ..setBaseUrl('http://localhost:8000')
      ..setClient(MockClient((request) async {
        final path = request.url.path;
        if (path == '/api/events/3') {
          return http.Response(json.encode(eventJson), 200);
        }
        if (path == '/api/events/3/ticket-types/') {
          return http.Response(
              json.encode({
                'items': [ticketTypeJson],
                'total': 1,
                'pages': 1
              }),
              200);
        }
        if (path == '/api/events/3/seats/') {
          return http.Response(
              json.encode({'items': [], 'total': 0, 'pages': 0}), 200);
        }
        if (path == '/api/users/me/events/3/reservation') {
          return http.Response('{}', 404);
        }
        return http.Response('{}', 404);
      }));
    addTearDown(api.reset);

    await setupApiTest();
    SharedPreferences.setMockInitialValues({
      'current_user':
          json.encode({'id': 1, 'username': 'user', 'role': 'user'}),
    });
    await tester.pumpWidget(wrapWithLocalization(
        const EventDetailScreen(eventId: 3, festivalName: 'Festival')));
    await tester.pumpAndSettle();

    expect(find.text('General'), findsOneWidget);
    expect(find.byTooltip('Edit'), findsNothing);
  });

  testWidgets('admin edits a ticket type and sends PUT with updated fields',
      (tester) async {
    http.Request? putRequest;
    final api = ApiService()
      ..setBaseUrl('http://localhost:8000')
      ..setClient(MockClient((request) async {
        final path = request.url.path;
        if (request.method == 'PUT' && path == '/api/ticket-types/7') {
          putRequest = request;
          return http.Response(
              json.encode({...ticketTypeJson, 'name': 'VIP', 'price': 25.0}),
              200);
        }
        if (path == '/api/events/3') {
          return http.Response(json.encode(eventJson), 200);
        }
        if (path == '/api/events/3/ticket-types/') {
          final name = putRequest == null ? 'General' : 'VIP';
          return http.Response(
              json.encode({
                'items': [
                  {...ticketTypeJson, 'name': name}
                ],
                'total': 1,
                'pages': 1
              }),
              200);
        }
        if (path == '/api/events/3/seats/') {
          return http.Response(
              json.encode({'items': [], 'total': 0, 'pages': 0}), 200);
        }
        if (path == '/api/users/me/events/3/reservation') {
          return http.Response('{}', 404);
        }
        return http.Response('{}', 404);
      }));
    addTearDown(api.reset);

    await setupApiTest();
    SharedPreferences.setMockInitialValues({
      'current_user':
          json.encode({'id': 1, 'username': 'admin', 'role': 'admin'}),
    });
    await tester.pumpWidget(wrapWithLocalization(
        const EventDetailScreen(eventId: 3, festivalName: 'Festival')));
    await tester.pumpAndSettle();

    expect(find.byTooltip('Edit'), findsOneWidget);
    await tester.tap(find.byTooltip('Edit'));
    await tester.pumpAndSettle();

    expect(find.text('Edit · Ticket Types'), findsOneWidget);
    await tester.enterText(find.byType(TextFormField).first, 'VIP');
    final priceField = find.byType(TextFormField).at(2);
    await tester.enterText(priceField, '25.00');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    expect(putRequest, isNotNull);
    final body = json.decode(putRequest!.body) as Map<String, dynamic>;
    expect(body['name'], 'VIP');
    expect(body['price'], 25.0);
    expect(body['capacity'], 100);
    expect(body['is_active'], true);
    expect(find.text('VIP'), findsOneWidget);
  });
}
