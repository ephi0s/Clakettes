import 'dart:convert';

import 'package:clakettes/services/api_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  late http.Request? captured;
  late String responseBody;
  late int statusCode;
  late List<String> paths;

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    captured = null;
    statusCode = 200;
    paths = [];
    responseBody = '{}';
    final api = ApiService()
      ..setBaseUrl('http://localhost:8000')
      ..setClient(MockClient((request) async {
        captured = request;
        paths.add(request.url.path);
        return http.Response(responseBody, statusCode,
            headers: {'Content-Type': 'application/json'});
      }));
    addTearDown(api.reset);
  });

  test('updateEventTicketType sends PUT with fields', () async {
    responseBody = json.encode({
      'id': 7,
      'event_id': 3,
      'name': 'General',
      'price': 12.5,
      'is_active': false,
    });

    final type = await ApiService()
        .updateEventTicketType(7, {'name': 'General', 'is_active': false});

    expect(captured!.method, 'PUT');
    expect(paths.last, '/api/ticket-types/7');
    expect(json.decode(captured!.body)['is_active'], false);
    expect(type.name, 'General');
    expect(type.isActive, false);
  });

  test('confirmReservation unwraps reservation envelope', () async {
    responseBody = json.encode({
      'message': 'Reservation confirmed',
      'reservation': {'id': 11, 'event_id': 3, 'status': 'confirmed'},
    });

    final reservation = await ApiService().confirmReservation(11);

    expect(captured!.method, 'POST');
    expect(paths.last, '/api/reservations/11/confirm');
    expect(reservation.id, 11);
    expect(reservation.eventId, 3);
    expect(reservation.status, 'confirmed');
  });

  test('cancelReservation unwraps reservation envelope', () async {
    responseBody = json.encode({
      'message': 'Reservation cancelled',
      'reservation': {'id': 11, 'event_id': 3, 'status': 'cancelled'},
    });

    final reservation = await ApiService().cancelReservation(11);

    expect(reservation.status, 'cancelled');
    expect(reservation.eventId, 3);
  });

  test('updateReservation and deleteReservation use REST paths', () async {
    responseBody =
        json.encode({'id': 11, 'event_id': 3, 'status': 'confirmed'});
    final updated =
        await ApiService().updateReservation(11, {'status': 'confirmed'});
    expect(captured!.method, 'PUT');
    expect(paths.last, '/api/reservations/11');
    expect(updated.status, 'confirmed');

    await ApiService().deleteReservation(11);
    expect(captured!.method, 'DELETE');
    expect(paths.last, '/api/reservations/11');
  });

  test('getEventAttendees sends filters and parses paginated envelope',
      () async {
    responseBody = json.encode({
      'items': [
        {'id': 5, 'event_id': 3, 'status': 'checked_in', 'guest_name': 'Ana'},
      ],
      'total': 1,
      'pages': 1,
    });

    final result = await ApiService()
        .getEventAttendees(3, status: 'checked_in', includeHidden: true);

    expect(paths.last, '/api/events/3/attendees/');
    expect(captured!.url.queryParameters['status'], 'checked_in');
    expect(captured!.url.queryParameters['include_hidden'], 'true');
    expect(result.total, 1);
    expect(result.items.single['guest_name'], 'Ana');
  });

  test('checkInAttendee unwraps attendee envelope', () async {
    responseBody = json.encode({
      'message': 'Check-in successful',
      'attendee': {'id': 5, 'event_id': 3, 'status': 'checked_in'},
    });

    final attendee = await ApiService().checkInAttendee(5);

    expect(captured!.method, 'POST');
    expect(paths.last, '/api/attendees/5/check-in');
    expect(attendee['status'], 'checked_in');
  });

  test('assignVip sends user_id and optional filters in query', () async {
    responseBody =
        json.encode({'id': 9, 'event_id': 3, 'user_id': 42, 'is_hidden': true});

    final attendee = await ApiService()
        .assignVip(3, userId: 42, seatId: 8, ticketTypeId: 2, isHidden: true);

    expect(captured!.method, 'POST');
    expect(paths.last, '/api/events/3/assign-vip');
    expect(captured!.url.queryParameters['user_id'], '42');
    expect(captured!.url.queryParameters['seat_id'], '8');
    expect(captured!.url.queryParameters['ticket_type_id'], '2');
    expect(captured!.url.queryParameters['is_hidden'], 'true');
    expect(attendee['user_id'], 42);
  });

  test('exportEventAttendeesCsv requests CSV endpoint', () async {
    responseBody = 'id,name\n5,Ana\n';
    final bytes = await ApiService().exportEventAttendeesCsv(3);
    expect(paths.last, '/api/events/3/attendees/export/csv');
    expect(utf8.decode(bytes), contains('Ana'));
  });

  test('createPaymentCheckout sends reservation_id without client amount', () async {
    responseBody = json.encode({
      'id': 31,
      'reservation_id': 11,
      'amount': 30.0,
      'currency': 'EUR',
      'provider': 'mock',
      'status': 'pending',
      'created_at': '2026-12-28T10:00:00',
      'updated_at': '2026-12-28T10:00:00',
    });

    final payment = await ApiService().createPaymentCheckout(reservationId: 11);

    expect(captured!.method, 'POST');
    expect(paths.last, '/api/payments/checkout');
    final body = json.decode(captured!.body) as Map<String, dynamic>;
    expect(body['reservation_id'], 11);
    expect(body.containsKey('amount'), false);
    expect(payment.reservationId, 11);
    expect(payment.amount, 30.0);
  });

  test('getAttendeeTicket and checkInByCode use ticket endpoints', () async {
    responseBody = json.encode({
      'attendee_id': 5,
      'event_id': 3,
      'code': 'opaque_ticket_code_123',
      'status': 'registered',
    });
    final ticket = await ApiService().getAttendeeTicket(5);
    expect(captured!.method, 'GET');
    expect(paths.last, '/api/attendees/5/ticket');
    expect(ticket['code'], 'opaque_ticket_code_123');

    responseBody = json.encode({
      'attendee_id': 5,
      'event_id': 3,
      'status': 'attended',
      'checked_in_at': '2026-12-28T10:00:00',
    });
    final result = await ApiService().checkInByCode(3, 'opaque_ticket_code_123');
    expect(captured!.method, 'POST');
    expect(paths.last, '/api/events/3/check-in');
    expect(json.decode(captured!.body)['code'], 'opaque_ticket_code_123');
    expect(result['status'], 'attended');
  });

  test('attendee CRUD uses REST paths', () async {
    responseBody =
        json.encode({'id': 5, 'event_id': 3, 'status': 'registered'});

    await ApiService().createEventAttendee(3, {'guest_name': 'Ana'});
    expect(captured!.method, 'POST');
    expect(paths.last, '/api/events/3/attendees/');

    await ApiService().getAttendee(5);
    expect(captured!.method, 'GET');
    expect(paths.last, '/api/attendees/5');

    await ApiService().updateAttendee(5, {'notes': 'VIP'});
    expect(captured!.method, 'PUT');
    expect(paths.last, '/api/attendees/5');

    await ApiService().deleteAttendee(5);
    expect(captured!.method, 'DELETE');
    expect(paths.last, '/api/attendees/5');
  });
}
