from app.config import settings
from app.models.festival import Festival
from app.models.payment import Payment
from app.models.registration import FestivalRegistration, RegistrationForm
from app.services.payment_providers import MockPaymentProvider, ProviderNotConfigured, get_provider


def _setup(db_session, owner_id, fee_amount=50.0):
    fest = Festival(name="Pagos Fest", is_active=True)
    db_session.add(fest)
    db_session.commit()
    db_session.refresh(fest)
    form = RegistrationForm(festival_id=fest.id, title="Form", is_active=True, fee_amount=fee_amount)
    db_session.add(form)
    db_session.commit()
    db_session.refresh(form)
    reg = FestivalRegistration(user_id=owner_id, festival_id=fest.id, form_id=form.id)
    db_session.add(reg)
    db_session.commit()
    db_session.refresh(reg)
    return reg


def test_checkout_uses_server_fee(client, db_session, auth_headers):
    headers, user = auth_headers
    reg = _setup(db_session, user.id)
    resp = client.post("/api/payments/checkout", json={"registration_id": reg.id, "amount": 1.0}, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["amount"] == 50.0


def test_checkout_rejects_foreign_registration(client, db_session, auth_headers, create_user):
    headers, _ = auth_headers
    owner, _ = create_user(username="owner", email="owner@example.com")
    reg = _setup(db_session, owner.id)
    resp = client.post("/api/payments/checkout", json={"registration_id": reg.id}, headers=headers)
    assert resp.status_code == 403


def test_confirm_provider_response_requires_admin(client, db_session, auth_headers):
    headers, user = auth_headers
    reg = _setup(db_session, user.id)
    payment = client.post("/api/payments/checkout", json={"registration_id": reg.id}, headers=headers).json()
    resp = client.post(f"/api/payments/{payment['id']}/confirm", json={"status": "paid"}, headers=headers)
    assert resp.status_code == 403


def test_mock_provider_disabled_in_production(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    assert MockPaymentProvider().confirm(Payment(amount=10.0)) == "failed"
    try:
        get_provider("mock")
    except ProviderNotConfigured:
        pass
    else:
        raise AssertionError("mock provider must be rejected in production")
