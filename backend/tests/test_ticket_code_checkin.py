"""Códigos de entrada opacos y acreditación en puerta."""

from datetime import datetime, timezone

from app.models.audit_log import AuditLog
from app.models.event import Event, EventAttendee, EventTicketType
from app.services.event.codes import issue_ticket_code


def _setup_event(db_session, festival_id):
    event = Event(
        festival_id=festival_id,
        title="Gala acreditación",
        event_type="gala",
        start_date=datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc),
        is_active=True,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    tt = EventTicketType(event_id=event.id, name="General", price=15.0, currency="EUR", capacity=20)
    db_session.add(tt)
    db_session.commit()
    db_session.refresh(tt)
    return event, tt


def test_codes_are_unique_and_opaque(client, db_session, auth_headers, festival_id):
    headers, _ = auth_headers
    event, tt = _setup_event(db_session, festival_id)
    res = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": [{"ticket_type_id": tt.id}, {"ticket_type_id": tt.id}]},
        headers=headers,
    )
    assert res.status_code == 201
    attendees = db_session.query(EventAttendee).filter(EventAttendee.reservation_id == res.json()["id"]).all()
    assert len(attendees) == 2
    codes = {a.ticket_code for a in attendees}
    assert len(codes) == 2
    for a in attendees:
        assert a.ticket_code and len(a.ticket_code) >= 32
        assert a.ticket_code != str(a.id)


def test_ticket_code_access_control(client, db_session, auth_headers, admin_headers, create_user, festival_id):
    headers, _ = auth_headers
    event, tt = _setup_event(db_session, festival_id)
    res = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": [{"ticket_type_id": tt.id}]},
        headers=headers,
    ).json()
    attendee = db_session.query(EventAttendee).filter(EventAttendee.reservation_id == res["id"]).first()

    own = client.get(f"/api/attendees/{attendee.id}/ticket", headers=headers)
    assert own.status_code == 200
    assert own.json()["code"] == attendee.ticket_code
    assert own.json()["status"] == "registered"

    other, _ = create_user(username="intruder", email="intruder@example.com")
    from app.auth import create_session

    _, other_token, _ = create_session(db_session, other.id)
    foreign = client.get(
        f"/api/attendees/{attendee.id}/ticket",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert foreign.status_code == 403

    admin = client.get(f"/api/attendees/{attendee.id}/ticket", headers=admin_headers[0])
    assert admin.status_code == 200
    assert admin.json()["code"] == attendee.ticket_code


def test_check_in_by_code_and_duplicate(client, db_session, auth_headers, admin_headers, festival_id):
    headers, _ = auth_headers
    event, tt = _setup_event(db_session, festival_id)
    res = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": [{"ticket_type_id": tt.id}]},
        headers=headers,
    ).json()
    attendee = db_session.query(EventAttendee).filter(EventAttendee.reservation_id == res["id"]).first()
    code = client.get(
        f"/api/attendees/{attendee.id}/ticket",
        headers=headers,
    ).json()["code"]

    resp = client.post(
        f"/api/events/{event.id}/check-in",
        json={"code": code},
        headers=admin_headers[0],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "attended"
    assert resp.json()["checked_in_at"]

    duplicate = client.post(
        f"/api/events/{event.id}/check-in",
        json={"code": code},
        headers=admin_headers[0],
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "already_checked_in"
    assert db_session.query(AuditLog).filter(AuditLog.action == "event.check_in").count() == 1


def test_check_in_rejects_invalid_and_cancelled_codes(client, db_session, auth_headers, admin_headers, festival_id):
    headers, _ = auth_headers
    event, tt = _setup_event(db_session, festival_id)
    res = client.post(
        f"/api/events/{event.id}/reservations/",
        json={"event_id": event.id, "attendees": [{"ticket_type_id": tt.id}]},
        headers=headers,
    ).json()
    attendee = db_session.query(EventAttendee).filter(EventAttendee.reservation_id == res["id"]).first()

    invalid = client.post(
        f"/api/events/{event.id}/check-in",
        json={"code": "not-a-real-code"},
        headers=admin_headers[0],
    )
    assert invalid.status_code == 404
    assert invalid.json()["code"] == "ticket_code_invalid"

    client.post(f"/api/reservations/{res['id']}/cancel", headers=headers)
    cancelled = client.post(
        f"/api/events/{event.id}/check-in",
        json={"code": attendee.ticket_code},
        headers=admin_headers[0],
    )
    assert cancelled.status_code == 409
    assert cancelled.json()["code"] == "ticket_cancelled"


def test_legacy_attendee_issues_code_on_demand(client, db_session, admin_headers, festival_id):
    event, _ = _setup_event(db_session, festival_id)
    legacy = EventAttendee(event_id=event.id, status="registered", ticket_code=None)
    db_session.add(legacy)
    db_session.commit()
    db_session.refresh(legacy)

    ticket = client.get(f"/api/attendees/{legacy.id}/ticket", headers=admin_headers[0])
    assert ticket.status_code == 200
    assert len(ticket.json()["code"]) >= 32

    checkin = client.post(
        f"/api/events/{event.id}/check-in",
        json={"code": ticket.json()["code"]},
        headers=admin_headers[0],
    )
    assert checkin.status_code == 200
    assert checkin.json()["attendee_id"] == legacy.id


def test_issue_ticket_code_uniqueness():
    assert len({issue_ticket_code() for _ in range(50)}) == 50
