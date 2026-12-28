"""Salas reutilizables y detección de conflictos por sala/franja."""

from app.models.event import Event


def _body(festival_id, name="Sala A", start="2026-12-20T18:00:00", end="2026-12-20T20:00:00", room_id=None):
    return {
        "festival_id": festival_id,
        "title": f"Evento en {name}",
        "event_type": "screening",
        "start_date": start,
        "end_date": end,
        "venue": None if room_id is not None else name,
        "room_id": room_id,
    }


def test_room_crud_and_permissions(client, db_session, auth_headers, admin_headers, festival_id):
    headers, _ = auth_headers
    admin = admin_headers[0]

    forbidden = client.post("/api/rooms/", json={"name": "Sala", "festival_id": festival_id}, headers=headers)
    assert forbidden.status_code == 403

    created = client.post(
        "/api/rooms/",
        json={"name": "Sala A", "venue": "Cine Yelmo", "capacity": 120, "festival_id": festival_id},
        headers=admin,
    )
    assert created.status_code == 201, created.text
    room_id = created.json()["id"]
    assert created.json()["capacity"] == 120

    template = client.post("/api/rooms/", json={"name": "Plantilla Global", "is_template": True}, headers=admin)
    assert template.status_code == 201

    listed = client.get(f"/api/rooms/?festival_id={festival_id}", headers=headers)
    assert room_id in [r["id"] for r in listed.json()["items"]]
    assert template.json()["id"] in [r["id"] for r in listed.json()["items"]]

    only_festival = client.get(f"/api/rooms/?festival_id={festival_id}&include_templates=false", headers=headers)
    assert room_id in [r["id"] for r in only_festival.json()["items"]]
    assert template.json()["id"] not in [r["id"] for r in only_festival.json()["items"]]

    updated = client.put(f"/api/rooms/{room_id}", json={"capacity": 150}, headers=admin)
    assert updated.status_code == 200
    assert updated.json()["capacity"] == 150

    deleted = client.delete(f"/api/rooms/{template.json()['id']}", headers=admin)
    assert deleted.status_code == 200


def test_room_conflict_and_legacy_venue_compatibility(client, db_session, admin_headers, festival_id):
    admin = admin_headers[0]
    room = client.post(
        "/api/rooms/", json={"name": "Sala A", "capacity": 100, "festival_id": festival_id}, headers=admin
    ).json()

    first = client.post(
        "/api/festivals/{}/events/".format(festival_id), json=_body(festival_id, room_id=room["id"]), headers=admin
    )
    assert first.status_code == 201, first.text
    assert first.json()["room_id"] == room["id"]

    overlap = client.post(
        f"/api/festivals/{festival_id}/events/",
        json=_body(festival_id, start="2026-12-20T19:00:00", end="2026-12-20T21:00:00", room_id=room["id"]),
        headers=admin,
    )
    assert overlap.status_code == 409

    check = client.get(
        f"/api/festivals/{festival_id}/events/check-conflict",
        params={"room_id": room["id"], "start_date": "2026-12-20T19:00:00"},
        headers=admin,
    )
    assert check.status_code == 200
    assert check.json()["conflict"] == first.json()["id"]

    free_slot = client.post(
        f"/api/festivals/{festival_id}/events/",
        json=_body(festival_id, start="2026-12-20T21:00:00", end="2026-12-20T23:00:00", room_id=room["id"]),
        headers=admin,
    )
    assert free_slot.status_code == 201

    legacy_clash = client.post(
        f"/api/festivals/{festival_id}/events/",
        json=_body(festival_id, name="Sala A", start="2026-12-20T19:00:00"),
        headers=admin,
    )
    assert legacy_clash.status_code == 409

    legacy_first = client.post(
        f"/api/festivals/{festival_id}/events/",
        json=_body(festival_id, name="Sala Legacy", start="2026-12-21T18:00:00"),
        headers=admin,
    )
    assert legacy_first.status_code == 201
    room_clash = client.post(
        f"/api/festivals/{festival_id}/events/",
        json=_body(
            festival_id,
            room_id=room["id"],
            start="2026-12-21T18:00:00",
            end="2026-12-21T20:00:00",
        ),
        headers=admin,
    )
    assert room_clash.status_code == 201  # Sala Legacy != Sala A


def test_delete_room_unlinks_events(client, db_session, admin_headers, festival_id):
    admin = admin_headers[0]
    room = client.post("/api/rooms/", json={"name": "Sala B", "festival_id": festival_id}, headers=admin).json()
    event = client.post(
        f"/api/festivals/{festival_id}/events/",
        json=_body(festival_id, room_id=room["id"]),
        headers=admin,
    ).json()

    assert client.delete(f"/api/rooms/{room['id']}", headers=admin).status_code == 200
    db_session.expire_all()
    db_event = db_session.query(Event).filter(Event.id == event["id"]).first()
    assert db_event.room_id is None
