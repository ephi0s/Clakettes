from datetime import datetime, timedelta, timezone

from app.enums import UserRoleStatus
from app.models.role import Role
from app.models.user_role import UserRole
from app.routers.permissions import is_admin
from app.services.role_service import RoleService


def _setup(db_session, create_user, **dates):
    user, _ = create_user(username="expiring", email="expiring@example.com", role="user")
    role = db_session.query(Role).filter(Role.name == "admin").first()
    if role is None:
        role = Role(name="admin", display_name="Admin", scope="global", hierarchy_level=100)
        db_session.add(role)
        db_session.commit()
        db_session.refresh(role)
    assignment = UserRole(
        user_id=user.id,
        role_id=role.id,
        festival_id=None,
        status=UserRoleStatus.ACTIVE,
        **dates,
    )
    db_session.add(assignment)
    db_session.commit()
    db_session.refresh(user)
    return user, assignment


def test_expired_role_does_not_grant_admin(db_session, create_user):
    user, _ = _setup(
        db_session,
        create_user,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1),
    )
    assert is_admin(user, db_session) is False
    assert is_admin(user) is False


def test_future_role_does_not_grant_admin(db_session, create_user):
    user, _ = _setup(
        db_session,
        create_user,
        start_date=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1),
    )
    assert is_admin(user, db_session) is False
    assert is_admin(user) is False


def test_active_role_grants_admin(db_session, create_user):
    user, _ = _setup(
        db_session,
        create_user,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1),
    )
    assert is_admin(user, db_session) is True
    assert is_admin(user) is True


def test_expire_job_marks_passed_deadlines(db_session, create_user):
    _, assignment = _setup(
        db_session,
        create_user,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1),
    )
    assert RoleService().expire_time_limited_roles(db_session) == 1
    db_session.refresh(assignment)
    assert assignment.status == UserRoleStatus.EXPIRED
