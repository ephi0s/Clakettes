from datetime import datetime, timedelta, timezone

from app.auth import create_session
from app.models.festival import Festival
from app.models.user_session import UserSession
from app.services.audit_service import AuditService
from app.services.auth_session_service import touch_session


def test_audit_log_does_not_commit_pending_work(db_session, create_user):
    user, _ = create_user()
    db_session.add(Festival(name="NoCommit"))
    AuditService().log(db_session, "test.pending", actor_user_id=user.id)
    db_session.rollback()
    assert db_session.query(Festival).filter(Festival.name == "NoCommit").count() == 0


def test_audit_log_commits_standalone_entry(db_session, create_user):
    user, _ = create_user()
    entry = AuditService().log(db_session, "test.standalone", actor_user_id=user.id)
    db_session.expire_all()
    assert db_session.get(type(entry), entry.id) is not None


def test_touch_session_does_not_commit_pending_work(db_session, create_user):
    user, _ = create_user()
    session, _, _ = create_session(db_session, user.id)
    db_session.expire_all()
    row = db_session.query(UserSession).filter(UserSession.id == session.id).first()
    row.last_used_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
    db_session.commit()

    db_session.add(Festival(name="PendingTouch"))
    touch_session(db_session, row)
    db_session.rollback()
    assert db_session.query(Festival).filter(Festival.name == "PendingTouch").count() == 0
