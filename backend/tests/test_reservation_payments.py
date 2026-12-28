"""Integración de ticketing propio: pago ligado a reserva de evento."""

from datetime import datetime, timezone

from app.config import settings
from app.models.audit_log import AuditLog
from app.models.event import Event, EventAttendee, EventReservation, EventSeat, EventTicketType
from app.models.payment import Payment


def _setup_event(db_session, festival_id, price=15.0):
    event = Event(
        festival_id=festival_id,
        title="Gala con entradas",
        event_type="gala",
        start_date=datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc),
        is_active=True,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    tt = EventTicketType(event_id=event.id, name="General", price=price, currency="EUR", capacity=100)
    db_session.add(tt)
    db_session.commit()
    db_session.refresh(tt)
    seat = EventSeat(event_id=event.id, row_label="A", number=1, status="available", ticket_type_id=tt.id)
    db_session.add(seat)
    db_session.commit()
    db_session.refresh(seat)
    return event, tt, seat


def _create_reservation(client, headers, event, tt, seat=None, quantity=1):
    attendees = []
    for i in range(quantity):
        item = {"ticket_type_id": tt.id}
        if seat is not None and i == 0:
            item["seat_id"] = seat.id
        attendees.append(item)
    resp = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": attendees},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_checkout_uses_server_price_for_reservation(client, db_session, auth_headers, festival_id):
    headers, _ = auth_headers
    event, tt, _ = _setup_event(db_session, festival_id, price=15.0)
    res = _create_reservation(client, headers, event, tt, quantity=2)

    resp = client.post(
        "/api/payments/checkout",
        json={"reservation_id": res["id"], "amount": 1.0},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["amount"] == 30.0
    assert body["reservation_id"] == res["id"]
    assert body["status"] == "pending"
    assert body["provider_ref"]
    payment = db_session.query(Payment).filter(Payment.id == body["id"]).first()
    assert payment.reservation_id == res["id"]


def test_checkout_rejects_foreign_reservation(client, db_session, auth_headers, create_user, festival_id):
    headers, _ = auth_headers
    other, password = create_user(username="other", email="other@example.com")
    from app.auth import create_session

    _, other_token, _ = create_session(db_session, other.id)
    other_headers = {"Authorization": f"Bearer {other_token}"}
    event, tt, _ = _setup_event(db_session, festival_id)
    res = _create_reservation(client, headers, event, tt)

    resp = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=other_headers)
    assert resp.status_code == 403


def test_checkout_rejects_free_reservation(client, db_session, auth_headers, festival_id):
    headers, _ = auth_headers
    event, tt, _ = _setup_event(db_session, festival_id, price=0.0)
    res = _create_reservation(client, headers, event, tt)

    resp = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=headers)
    assert resp.status_code == 422


def test_checkout_requires_single_target(client, auth_headers):
    headers, _ = auth_headers
    resp = client.post(
        "/api/payments/checkout",
        json={"event_id": 1, "reservation_id": 1},
        headers=headers,
    )
    assert resp.status_code == 422


def test_mock_webhook_confirms_payment_and_reservation(client, db_session, auth_headers, festival_id, monkeypatch):
    headers, user = auth_headers
    secret = "test-webhook-secret"
    monkeypatch.setattr(settings, "MOCK_WEBHOOK_SECRET", secret)
    event, tt, seat = _setup_event(db_session, festival_id)
    res = _create_reservation(client, headers, event, tt, seat=seat)
    payment = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=headers).json()

    resp = client.post(
        "/api/payments/webhook/mock",
        json={"provider_ref": payment["provider_ref"], "status": "paid"},
        headers={"x-webhook-secret": secret},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "paid"

    reservation = db_session.query(EventReservation).filter(EventReservation.id == res["id"]).first()
    assert reservation.status == "confirmed"
    assert reservation.confirmed_at is not None
    attendee = db_session.query(EventAttendee).filter(EventAttendee.reservation_id == res["id"]).first()
    assert attendee.status == "registered"
    assert db_session.query(AuditLog).filter(AuditLog.action == "reservation.payment_paid").count() == 1

    duplicate = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=headers)
    assert duplicate.status_code == 409


def test_refund_cancels_reservation_and_releases_seat(
    client, db_session, auth_headers, admin_headers, festival_id, monkeypatch
):
    headers, _ = auth_headers
    monkeypatch.setattr(settings, "MOCK_WEBHOOK_SECRET", "test-webhook-secret")
    event, tt, seat = _setup_event(db_session, festival_id)
    res = _create_reservation(client, headers, event, tt, seat=seat)
    payment = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=headers).json()
    client.post(
        "/api/payments/webhook/mock",
        json={"provider_ref": payment["provider_ref"], "status": "paid"},
        headers={"x-webhook-secret": "test-webhook-secret"},
    )

    resp = client.post(f"/api/payments/{payment['id']}/refund", headers=admin_headers[0])
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "refunded"

    reservation = db_session.query(EventReservation).filter(EventReservation.id == res["id"]).first()
    assert reservation.status == "cancelled"
    attendee = db_session.query(EventAttendee).filter(EventAttendee.reservation_id == res["id"]).first()
    assert attendee.status == "cancelled"
    db_session.refresh(seat)
    assert seat.status == "available"


def test_user_lists_own_reservation_payments(client, db_session, auth_headers, create_user, festival_id):
    headers, _ = auth_headers
    event, tt, _ = _setup_event(db_session, festival_id)
    res = _create_reservation(client, headers, event, tt)
    payment = client.post("/api/payments/checkout", json={"reservation_id": res["id"]}, headers=headers).json()

    resp = client.get("/api/payments/", headers=headers)
    assert resp.status_code == 200
    assert payment["id"] in [p["id"] for p in resp.json()["items"]]

    other, _ = create_user(username="other2", email="other2@example.com")
    from app.auth import create_session

    _, other_token, _ = create_session(db_session, other.id)
    other_resp = client.get("/api/payments/", headers={"Authorization": f"Bearer {other_token}"})
    assert payment["id"] not in [p["id"] for p in other_resp.json()["items"]]
