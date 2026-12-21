import pytest

from app import bootstrap


def test_failed_migration_aborts_startup(monkeypatch):
    monkeypatch.setattr(bootstrap, "is_testing", lambda: False)
    monkeypatch.delenv("SKIP_AUTO_MIGRATE", raising=False)

    def _fail(_args):
        raise RuntimeError("alembic failed")

    monkeypatch.setattr(bootstrap, "_run_alembic", _fail)
    with pytest.raises(RuntimeError, match="alembic failed"):
        bootstrap._run_migrations()


def test_migration_skipped_when_testing(monkeypatch):
    monkeypatch.setattr(bootstrap, "is_testing", lambda: True)
    monkeypatch.setattr(bootstrap, "_run_alembic", lambda _args: pytest.fail("must not run"))
    bootstrap._run_migrations()
