"""Coherencia de los contadores de EventTicketType con reservas y asistentes."""

from datetime import datetime, timezone

from app.config import settings
from app.models.event import Event, EventAttendee, EventTicketType


def _setup_event(db_session, festival_id, capacity=10):
    event = Event(
        festival_id=festival_id,
        title="Gala contadores",
        event_type="gala",
        start_date=datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc),
        is_active=True,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    tt = EventTicketType(event_id=event.id, name="General", price=15.0, currency="EUR", capacity=capacity)
    db_session.add(tt)
    db_session.commit()
    db_session.refresh(tt)
    return event, tt


def _counts(db_session, tt):
    db_session.refresh(tt)
    return (tt.reserved_count, tt.sold_count, tt.assigned_count, tt.available_count)


def test_reservation_payment_and_refund_counters(
    client, db_session, auth_headers, admin_headers, festival_id, monkeypatch
):
    headers, _ = auth_headers
    secret = "counters-webhook-secret"
    monkeypatch.setattr(settings, "MOCK_WEBHOOK_SECRET", secret)
    event, tt = _setup_event(db_session, festival_id, capacity=10)

    res = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": [{"ticket_type_id": tt.id}, {"ticket_type_id": tt.id}]},
        headers=headers,
    ).json()
    assert _counts(db_session, tt) == (2, 0, 0, 8)

    payment = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=headers).json()
    client.post(
        "/api/payments/webhook/mock",
        json={"provider_ref": payment["provider_ref"], "status": "paid"},
        headers={"x-webhook-secret": secret},
    )
    assert _counts(db_session, tt) == (0, 2, 0, 8)

    client.post(f"/api/payments/{payment['id']}/refund", headers=admin_headers[0])
    assert _counts(db_session, tt) == (0, 0, 0, 10)


def test_cancel_pending_reservation_releases_reserved_count(client, db_session, auth_headers, festival_id):
    headers, _ = auth_headers
    event, tt = _setup_event(db_session, festival_id)
    res = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": [{"ticket_type_id": tt.id}]},
        headers=headers,
    ).json()
    assert _counts(db_session, tt) == (1, 0, 0, 9)

    client.post(f"/api/reservations/{res['id']}/cancel", headers=headers)
    assert _counts(db_session, tt) == (0, 0, 0, 10)


def test_vip_and_manual_guest_counters(client, db_session, auth_headers, admin_headers, festival_id):
    headers, user = auth_headers
    admin = admin_headers[0]
    event, tt = _setup_event(db_session, festival_id)
    tt2 = EventTicketType(event_id=event.id, name="VIP", price=0.0, currency="EUR", capacity=5)
    db_session.add(tt2)
    db_session.commit()
    db_session.refresh(tt2)

    vip = client.post(
        f"/api/events/{event.id}/assign-vip",
        params={"user_id": user.id, "ticket_type_id": tt.id},
        headers=admin,
    )
    assert vip.status_code == 201, vip.text
    assert _counts(db_session, tt) == (0, 0, 1, 9)

    changed = client.put(
        f"/api/attendees/{vip.json()['id']}",
        json={"ticket_type_id": tt2.id},
        headers=admin,
    )
    assert changed.status_code == 200
    assert _counts(db_session, tt) == (0, 0, 0, 10)
    assert _counts(db_session, tt2) == (0, 0, 1, 4)

    guest = client.post(
        f"/api/events/{event.id}/attendees/",
        json={"is_guest": True, "guest_name": "Ana", "ticket_type_id": tt2.id},
        headers=headers,
    )
    assert guest.status_code == 201
    assert _counts(db_session, tt2) == (0, 0, 2, 3)

    deleted = client.delete(f"/api/attendees/{guest.json()['id']}", headers=admin)
    assert deleted.status_code == 200
    assert _counts(db_session, tt2) == (0, 0, 1, 4)

    attendee = db_session.query(EventAttendee).filter(EventAttendee.id == vip.json()["id"]).first()
    assert attendee.ticket_type_id == tt2.id
