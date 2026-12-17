from datetime import timedelta

from app import database as app_database
from app.models.base import Base
from app.models.chat_moderation import ChatOutbox, _utcnow
from app.services.message_queue_service import MessageQueueService

Base.metadata.create_all(bind=app_database.engine)


def _enqueue(db, svc, message_id, created_at, attempts=0, status="pending"):
    row = svc.enqueue(
        db,
        message_id=message_id,
        node_origin="peer.example",
        subject="clakettes.chat.1",
        payload={"content": message_id},
    )
    row.created_at = created_at
    row.attempts = attempts
    row.status = status
    db.commit()
    db.refresh(row)
    return row


def test_pending_filters_orders_and_limits_in_sql(db_session):
    svc = MessageQueueService(backoff_base_seconds=60)
    now = _utcnow()
    _enqueue(db_session, svc, "due-2", now - timedelta(seconds=120))
    _enqueue(db_session, svc, "due-1", now - timedelta(seconds=180))
    _enqueue(db_session, svc, "not-due", now, attempts=1)
    _enqueue(db_session, svc, "sent", now - timedelta(seconds=600), status="sent")

    assert [row.message_id for row in svc.pending(db_session)] == ["due-1", "due-2"]
    assert [row.message_id for row in svc.pending(db_session, limit=1)] == ["due-1"]
    assert svc.pending(db_session, limit=0) == []


def test_pending_respects_backoff_threshold(db_session):
    svc = MessageQueueService(backoff_base_seconds=60)
    now = _utcnow()
    row = _enqueue(db_session, svc, "retry", now - timedelta(seconds=30), attempts=1)

    assert svc.pending(db_session) == []
    assert db_session.query(ChatOutbox).filter(ChatOutbox.id == row.id).one().status == "pending"
