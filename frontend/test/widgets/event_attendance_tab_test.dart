import 'dart:convert';

import 'package:clakettes/services/api_service.dart';
import 'package:clakettes/widgets/event_attendance_tab.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';

import '../screens/test_helper.dart';

void main() {
  final List<http.Request> requests = [];

  Future<http.Response> mockResponse(http.Request request) async {
    requests.add(request);
    final path = request.url.path;
    final method = request.method;
    if (path == '/api/events/3/reservations/') {
      return http.Response(
          json.encode({
            'items': [
              {
                'id': 11,
                'event_id': 3,
                'status': 'pending',
                'total_quantity': 1
              },
            ],
            'total': 1,
            'pages': 1,
          }),
          200);
    }
    if (path == '/api/events/3/attendees/') {
      if (method == 'POST') {
        final body = json.decode(request.body) as Map<String, dynamic>;
        return http.Response(
            json.encode({'id': 20, 'event_id': 3, ...body}), 201);
      }
      return http.Response(
          json.encode({
            'items': [
              {
                'id': 5,
                'event_id': 3,
                'status': 'registered',
                'guest_name': 'Ana'
              },
            ],
            'total': 1,
            'pages': 1,
          }),
          200);
    }
    if (path == '/api/events/3/attendees/counts') {
      return http.Response(json.encode({'total': 1, 'registered': 1}), 200);
    }
    if (path == '/api/events/3/assign-vip' && method == 'POST') {
      return http.Response(
          json.encode(
              {'id': 21, 'event_id': 3, 'user_id': 42, 'status': 'registered'}),
          201);
    }
    if (path.startsWith('/api/reservations/11/') && method == 'POST') {
      return http.Response(
          json.encode({'id': 11, 'event_id': 3, 'status': 'confirmed'}), 200);
    }
    if (path == '/api/attendees/5/check-in' && method == 'POST') {
      return http.Response(
          json.encode({
            'message': 'Check-in successful',
            'attendee': {'id': 5, 'status': 'attended'}
          }),
          200);
    }
    if (path == '/api/attendees/5/ticket') {
      return http.Response(
          json.encode({
            'attendee_id': 5,
            'event_id': 3,
            'code': 'opaque_code_xyz',
            'status': 'registered'
          }),
          200);
    }
    if (path == '/api/events/3/check-in' && method == 'POST') {
      return http.Response(
          json.encode({
            'attendee_id': 5,
            'event_id': 3,
            'status': 'attended',
            'checked_in_at': '2026-12-28T10:00:00'
          }),
          200);
    }
    return http.Response('{}', 404);
  }

  Future<void> pumpTab(WidgetTester tester, {required int initialTab}) async {
    requests.clear();
    await setupApiTest();
    final api = ApiService()
      ..setBaseUrl('http://localhost:8000')
      ..setClient(MockClient(mockResponse));
    addTearDown(api.reset);
    await tester.pumpWidget(wrapWithLocalization(EventAttendanceTab(
      eventId: 3,
      onChanged: () {},
    )));
    await tester.pump();
    await tester.pumpAndSettle();
    if (initialTab == 1) {
      await tester.tap(find.text('Attendees (1)'));
      await tester.pumpAndSettle();
    }
  }

  testWidgets('confirms a pending reservation', (tester) async {
    await pumpTab(tester, initialTab: 0);

    expect(find.text('#11 · pending'), findsOneWidget);
    await tester.tap(find.byTooltip('Confirm'));
    await tester.pumpAndSettle();

    final confirm =
        requests.where((r) => r.url.path == '/api/reservations/11/confirm');
    expect(confirm.length, 1);
    expect(confirm.first.method, 'POST');
  });

  testWidgets('checks in an attendee', (tester) async {
    await pumpTab(tester, initialTab: 1);

    expect(find.text('Ana'), findsOneWidget);
    expect(find.text('total: 1'), findsOneWidget);
    await tester.tap(find.byTooltip('Check in'));
    await tester.pumpAndSettle();

    final checkIn =
        requests.where((r) => r.url.path == '/api/attendees/5/check-in');
    expect(checkIn.length, 1);
    expect(checkIn.first.method, 'POST');
  });

  testWidgets('assigns a VIP user with query parameters', (tester) async {
    await pumpTab(tester, initialTab: 1);

    await tester.tap(find.text('Assign VIP'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).first, '42');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    final assign =
        requests.where((r) => r.url.path == '/api/events/3/assign-vip');
    expect(assign.length, 1);
    expect(assign.first.method, 'POST');
    expect(assign.first.url.queryParameters['user_id'], '42');
  });

  testWidgets('creates a manual guest', (tester) async {
    await pumpTab(tester, initialTab: 1);

    await tester.tap(find.text('Add guest'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).first, 'Elena');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    final create = requests.where(
        (r) => r.url.path == '/api/events/3/attendees/' && r.method == 'POST');
    expect(create.length, 1);
    final body = json.decode(create.first.body) as Map<String, dynamic>;
    expect(body['is_guest'], true);
    expect(body['guest_name'], 'Elena');
  });

  testWidgets('shows ticket code for an attendee', (tester) async {
    await pumpTab(tester, initialTab: 1);

    await tester.tap(find.byTooltip('Ticket code'));
    await tester.pumpAndSettle();

    expect(find.text('opaque_code_xyz'), findsOneWidget);
    expect(
        requests.any((r) => r.url.path == '/api/attendees/5/ticket'), isTrue);
  });

  testWidgets('checks in by ticket code', (tester) async {
    await pumpTab(tester, initialTab: 1);

    await tester.tap(find.text('Validate code'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField), 'opaque_code_xyz');
    await tester.tap(find.text('Check in'));
    await tester.pumpAndSettle();

    final checkIn =
        requests.where((r) => r.url.path == '/api/events/3/check-in');
    expect(checkIn.length, 1);
    expect(checkIn.first.method, 'POST');
    expect(json.decode(checkIn.first.body)['code'], 'opaque_code_xyz');
  });
}
