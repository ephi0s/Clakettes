part of '../api_service.dart';

/// Llamadas de event_.
extension EventApi on ApiService {
  /// Obtiene los eventos paginados de un festival, con filtro opcional de tipo.
  Future<PaginatedResult<FestivalEvent>> getEvents(int festivalId,
      {int page = 1, int size = 20, String? eventType}) async {
    final params = <String, String>{'page': '$page', 'size': '$size'};
    if (eventType != null) params['event_type'] = eventType;
    final data = await _get('/festivals/$festivalId/events/', params);
    return _paginated(data, FestivalEvent.fromJson);
  }

  /// Crea un evento en un festival y devuelve el [FestivalEvent] creado.
  Future<FestivalEvent> createEvent(int festivalId, FestivalEvent e) async {
    final data = await create('/festivals/$festivalId/events/', e.toJson());
    return FestivalEvent.fromJson(data);
  }

  /// Obtiene los eventos en los que el usuario actual está registrado (lista plana).
  Future<List<FestivalEvent>> getMyEvents() async {
    final data = await request('GET', '/users/me/events/');
    return (data as List).map((j) => FestivalEvent.fromJson(j)).toList();
  }

  /// Obtiene un evento por su id.
  Future<FestivalEvent> getEvent(int eventId) async {
    final data = await request('GET', '/events/$eventId');
    return FestivalEvent.fromJson(data);
  }

  /// Actualiza los campos indicados de un evento.
  Future<FestivalEvent> updateEvent(
      int eventId, Map<String, dynamic> fields) async {
    final data = await _put('/events/$eventId', fields);
    return FestivalEvent.fromJson(data);
  }

  /// Elimina un evento por su id.
  Future<void> deleteEvent(int eventId) async {
    await request('DELETE', '/events/$eventId');
  }

  Future<PaginatedResult<FestivalEvent>> getProgramacion(int festivalId,
      {int page = 1, int size = 50, String? venue}) async {
    final params = <String, String>{'page': '$page', 'size': '$size'};
    if (venue != null && venue.isNotEmpty) params['venue'] = venue;
    final data =
        await _get('/festivals/$festivalId/events/programacion', params);
    return _paginated(data, FestivalEvent.fromJson);
  }

  Future<Map<String, dynamic>> checkEventConflict(int festivalId,
      {required String venue,
      required DateTime start,
      DateTime? end,
      int? excludeEventId}) async {
    final params = <String, String>{
      'venue': venue,
      'start_date': start.toIso8601String()
    };
    if (end != null) params['end_date'] = end.toIso8601String();
    if (excludeEventId != null) params['exclude_event_id'] = '$excludeEventId';
    return Map<String, dynamic>.from(
        await _get('/festivals/$festivalId/events/check-conflict', params)
            as Map);
  }

  /// Obtiene el bloque de cribado de un evento, con filtros opcionales.
  Future<EventScreenings> getEventScreenings(int eventId,
      {String? status,
      bool includeDisqualified = true,
      int? participantTagId,
      String? participantTagCategory,
      bool participantTagVerifiedOnly = false}) async {
    final params = <String, String>{};
    if (status != null) params['status'] = status;
    if (!includeDisqualified) params['include_disqualified'] = 'false';
    if (participantTagId != null) {
      params['participant_tag_id'] = '$participantTagId';
    }
    if (participantTagCategory != null) {
      params['participant_tag_category'] = participantTagCategory;
    }
    if (participantTagVerifiedOnly) {
      params['participant_tag_verified_only'] = 'true';
    }
    final query = params.entries
        .map((e) => '${e.key}=${Uri.encodeComponent(e.value)}')
        .join('&');
    final data = await request(
        'GET', '/events/$eventId/screenings${query.isEmpty ? '' : '?$query'}');
    return EventScreenings.fromJson(Map<String, dynamic>.from(data as Map));
  }

  /// Cambia el estado de cribado de una obra proyectada.
  Future<void> setScreeningStatus(int eventId, int shortfilmId, String status,
      {String? reason}) async {
    await request('PATCH', '/events/$eventId/screenings/$shortfilmId',
        body: json.encode({'status': status, 'status_reason': reason}));
  }

  /// Guarda las notas y la anotación del jurado para una obra proyectada.
  Future<void> setScreeningNotes(int eventId, int shortfilmId,
      {String? juryNotes, String? minutes, String? annotation}) async {
    await request('PUT', '/events/$eventId/screenings/$shortfilmId/notes',
        body: json.encode({
          'jury_notes': juryNotes,
          'minutes': minutes,
          'annotation': annotation,
        }));
  }

  Future<List<int>> setEventScreenings(
      int eventId, List<int> shortfilmIds) async {
    final data = await request('PUT', '/events/$eventId/screenings',
        body: json.encode({'shortfilm_ids': shortfilmIds}));
    return List<int>.from((data as Map)['shortfilm_ids'] as List? ?? []);
  }

  Future<Map<String, dynamic>> getEventOccupancy(int eventId) async {
    return Map<String, dynamic>.from(
        await request('GET', '/events/$eventId/occupancy') as Map);
  }

  Future<Payment> createPaymentCheckout(
      {int? registrationId,
      int? eventId,
      int? reservationId,
      double? amount,
      String currency = 'EUR'}) async {
    final body = <String, dynamic>{'currency': currency};
    if (registrationId != null) body['registration_id'] = registrationId;
    if (eventId != null) body['event_id'] = eventId;
    if (reservationId != null) body['reservation_id'] = reservationId;
    if (amount != null) body['amount'] = amount;
    final data = await create('/payments/checkout', body);
    return Payment.fromJson(data);
  }

  Future<PaginatedResult<Payment>> getPayments(
      {int page = 1, int size = 20, String? status}) async {
    final params = <String, String>{'page': '$page', 'size': '$size'};
    if (status != null) params['status'] = status;
    final data = await _get('/payments/', params);
    return _paginated(data, Payment.fromJson);
  }

  Future<Payment> confirmPayment(int paymentId) async {
    final data = await request('POST', '/payments/$paymentId/confirm');
    return Payment.fromJson(Map<String, dynamic>.from(data as Map));
  }

  Future<Payment> refundPayment(int paymentId) async {
    final data = await request('POST', '/payments/$paymentId/refund');
    return Payment.fromJson(Map<String, dynamic>.from(data as Map));
  }

  /// Obtiene los tipos de entrada de un evento.
  Future<List<EventTicketType>> getEventTicketTypes(int eventId,
      {int page = 1, int size = 20}) async {
    final data = await _get(
        '/events/$eventId/ticket-types/', {'page': '$page', 'size': '$size'});
    return _extractItems(data)
        .map((j) =>
            EventTicketType.fromJson(Map<String, dynamic>.from(j as Map)))
        .toList();
  }

  /// Crea un tipo de entrada para un evento.
  Future<EventTicketType> createEventTicketType(
      int eventId, EventTicketType t) async {
    final data = await create('/events/$eventId/ticket-types/', t.toJson());
    return EventTicketType.fromJson(data);
  }

  /// Actualiza los campos indicados de un tipo de entrada.
  Future<EventTicketType> updateEventTicketType(
      int ticketTypeId, Map<String, dynamic> fields) async {
    final data = await _put('/ticket-types/$ticketTypeId', fields);
    return EventTicketType.fromJson(data);
  }

  /// Elimina un tipo de entrada.
  Future<void> deleteEventTicketType(int ticketTypeId) async {
    await request('DELETE', '/ticket-types/$ticketTypeId');
  }

  /// Obtiene los asientos paginados de un evento, con filtro opcional de sección.
  Future<PaginatedResult<EventSeat>> getSeats(int eventId,
      {int page = 1, int size = 100, String? section}) async {
    final params = <String, String>{'page': '$page', 'size': '$size'};
    if (section != null) params['section'] = section;
    final data = await _get('/events/$eventId/seats/', params);
    return _paginated(data, EventSeat.fromJson);
  }

  /// Crea asientos en bloque para un evento y devuelve los [EventSeat] creados.
  Future<List<EventSeat>> bulkCreateSeats(
      int eventId, Map<String, dynamic> config) async {
    final data = await create('/events/$eventId/seats/bulk', config);
    return (data as List).map((j) => EventSeat.fromJson(j)).toList();
  }

  /// Obtiene las secciones de asientos de un evento.
  Future<List<String>> getSeatSections(int eventId) async {
    final data = await request('GET', '/events/$eventId/seats/sections');
    return (data as List).cast<String>();
  }

  /// Obtiene el recuento de asientos por estado de un evento.
  Future<Map<String, dynamic>> getSeatCounts(int eventId) async {
    return await request('GET', '/events/$eventId/seats/counts');
  }

  /// Actualiza los campos indicados de un asiento.
  Future<EventSeat> updateSeat(int seatId, Map<String, dynamic> fields) async {
    final data = await _put('/seats/$seatId', fields);
    return EventSeat.fromJson(data);
  }

  /// Libera un asiento reservado.
  Future<void> releaseSeat(int seatId) async {
    await request('POST', '/seats/$seatId/release');
  }

  /// Elimina un asiento.
  Future<void> deleteSeat(int seatId) async {
    await request('DELETE', '/seats/$seatId');
  }

  /// Obtiene la reserva del usuario actual para un evento, o `null` si no existe.
  Future<EventReservation?> getMyReservation(int eventId) async {
    try {
      final data =
          await request('GET', '/users/me/events/$eventId/reservation');
      return EventReservation.fromJson(data);
    } catch (e) {
      debugPrint('Error: $e');
      return null;
    }
  }

  /// Obtiene las reservas paginadas de un evento, con filtro opcional de estado.
  Future<PaginatedResult<EventReservation>> getEventReservations(int eventId,
      {int page = 1, int size = 20, String? status}) async {
    final params = <String, String>{'page': '$page', 'size': '$size'};
    if (status != null) params['status'] = status;
    final data = await _get('/events/$eventId/reservations/', params);
    return _paginated(data, EventReservation.fromJson);
  }

  /// Crea una reserva para un evento.
  Future<EventReservation> createReservation(
      int eventId, Map<String, dynamic> body) async {
    final data = await create('/events/$eventId/reservations/', body);
    return EventReservation.fromJson(data);
  }

  /// Confirma una reserva.
  Future<EventReservation> confirmReservation(int reservationId) async {
    final data = await request('POST', '/reservations/$reservationId/confirm');
    final reservation = data is Map ? data['reservation'] ?? data : data;
    return EventReservation.fromJson(
        Map<String, dynamic>.from(reservation as Map));
  }

  /// Cancela una reserva.
  Future<EventReservation> cancelReservation(int reservationId) async {
    final data = await request('POST', '/reservations/$reservationId/cancel');
    final reservation = data is Map ? data['reservation'] ?? data : data;
    return EventReservation.fromJson(
        Map<String, dynamic>.from(reservation as Map));
  }

  /// Actualiza los campos indicados de una reserva.
  Future<EventReservation> updateReservation(
      int reservationId, Map<String, dynamic> fields) async {
    final data = await _put('/reservations/$reservationId', fields);
    return EventReservation.fromJson(data);
  }

  /// Elimina una reserva.
  Future<void> deleteReservation(int reservationId) async {
    await request('DELETE', '/reservations/$reservationId');
  }

  /// Obtiene los asistentes paginados de un evento, con filtros opcionales.
  ///
  /// Devuelve mapas completos del backend para conservar campos de gestión
  /// (invitado, hidden, asiento, tipo de entrada) aún no modelados en Hive.
  Future<PaginatedResult<Map<String, dynamic>>> getEventAttendees(int eventId,
      {int page = 1,
      int size = 20,
      String? status,
      bool includeHidden = false}) async {
    final params = <String, String>{'page': '$page', 'size': '$size'};
    if (status != null) params['status'] = status;
    if (includeHidden) params['include_hidden'] = 'true';
    final data = await _get('/events/$eventId/attendees/', params);
    return _paginated(data, (j) => Map<String, dynamic>.from(j));
  }

  /// Crea un asistente en un evento (usuario registrado o invitado manual).
  Future<Map<String, dynamic>> createEventAttendee(
      int eventId, Map<String, dynamic> body) async {
    return Map<String, dynamic>.from(
        await create('/events/$eventId/attendees/', body) as Map);
  }

  /// Obtiene un asistente por su id.
  Future<Map<String, dynamic>> getAttendee(int attendeeId) async {
    return Map<String, dynamic>.from(
        await request('GET', '/attendees/$attendeeId') as Map);
  }

  /// Actualiza los campos indicados de un asistente.
  Future<Map<String, dynamic>> updateAttendee(
      int attendeeId, Map<String, dynamic> fields) async {
    return Map<String, dynamic>.from(
        await _put('/attendees/$attendeeId', fields) as Map);
  }

  /// Elimina un asistente y libera su asiento si lo tenía asignado.
  Future<void> deleteAttendee(int attendeeId) async {
    await request('DELETE', '/attendees/$attendeeId');
  }

  /// Registra el check-in de un asistente y devuelve el asistente actualizado.
  Future<Map<String, dynamic>> checkInAttendee(int attendeeId) async {
    final data = await request('POST', '/attendees/$attendeeId/check-in');
    final attendee = data is Map ? data['attendee'] ?? data : data;
    return Map<String, dynamic>.from(attendee as Map);
  }

  /// Obtiene el código opaco de entrada de un asistente (emite uno si es legacy).
  Future<Map<String, dynamic>> getAttendeeTicket(int attendeeId) async {
    return Map<String, dynamic>.from(
        await request('GET', '/attendees/$attendeeId/ticket') as Map);
  }

  /// Valida un código de entrada en la puerta del evento.
  Future<Map<String, dynamic>> checkInByCode(int eventId, String code) async {
    return Map<String, dynamic>.from(await create(
        '/events/$eventId/check-in', {'code': code.trim()}) as Map);
  }

  /// Obtiene los contadores de asistentes de un evento.
  Future<Map<String, dynamic>> getAttendeeCounts(int eventId) async {
    return Map<String, dynamic>.from(
        await request('GET', '/events/$eventId/attendees/counts') as Map);
  }

  /// Descarga el CSV de asistentes de un evento.
  Future<Uint8List> exportEventAttendeesCsv(int eventId) async {
    return getBytes('/events/$eventId/attendees/export/csv');
  }

  /// Asigna un usuario de plataforma como VIP/invitado del evento.
  Future<Map<String, dynamic>> assignVip(int eventId,
      {required int userId,
      int? seatId,
      int? ticketTypeId,
      bool isHidden = false}) async {
    final params = <String, String>{'user_id': '$userId'};
    if (seatId != null) params['seat_id'] = '$seatId';
    if (ticketTypeId != null) params['ticket_type_id'] = '$ticketTypeId';
    if (isHidden) params['is_hidden'] = 'true';
    final query = _buildQuery(params);
    final data = await request('POST', '/events/$eventId/assign-vip?$query');
    return Map<String, dynamic>.from(data as Map);
  }

  /// Estado de cribado de las obras de un festival, agregado por evento.
  /// Devuelve `{festival_id, screenings: [{shortfilm_id, status, is_disqualified, ...}]}`.
  Future<Map<String, dynamic>> getFestivalScreenings(int festivalId) async {
    final data = await request('GET', '/festivals/$festivalId/screenings');
    return Map<String, dynamic>.from(data as Map);
  }
}
