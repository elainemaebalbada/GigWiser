import json
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.payment import Payment
from app.models.user import User
from app.routers import payment as payment_module
from app.routers import xendit_webhook as webhook_module
from main import app


@pytest.fixture
def api_client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    try:
        yield client
    finally:
        app.dependency_overrides.clear()


def authenticate_as(user):
    app.dependency_overrides[get_current_user] = lambda: user


def webhook_payload(event_type="payment_session.completed"):
    return {
        "event": event_type,
        "data": {
            "payment_session_id": "test-session-001",
            "reference_id": "GW-TEST-001",
            "amount": 30000,
            "currency": "PHP",
            "country": "PH",
            "session_type": "PAY",
        },
    }


def verified_provider_session(status="ACTIVE", amount=Decimal("30000.00")):
    return {
        "checkout_session_id": "test-session-001",
        "payment_reference": "GW-TEST-001",
        "amount": amount,
        "currency": "PHP",
        "status": status,
        "provider_payment_id": (
            "xendit-payment-001" if status == "COMPLETED" else None
        ),
    }


def test_reconcile_requires_authentication(api_client, payment_records):
    response = api_client.post(
        f"/api/payments/{payment_records['payment'].id}/reconcile"
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required."


def test_reconcile_rejects_non_client_role(
    api_client, payment_records
):
    authenticate_as(payment_records["freelancer"])

    response = api_client.post(
        f"/api/payments/{payment_records['payment'].id}/reconcile"
    )

    assert response.status_code == 403


def test_reconcile_rejects_payment_owned_by_another_client(
    api_client, db_session, payment_records
):
    other_client = User(
        full_name="Other Client",
        username="other_client",
        email="other-client@example.test",
        role="client",
    )
    db_session.add(other_client)
    db_session.flush()

    payment = payment_records["payment"]
    payment.client_id = other_client.id
    db_session.commit()

    authenticate_as(payment_records["client"])

    response = api_client.post(
        f"/api/payments/{payment.id}/reconcile"
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not own this payment."


def test_reconcile_rejects_non_xendit_payment(
    api_client, db_session, payment_records
):
    payment = payment_records["payment"]
    payment.provider = "other_provider"
    db_session.commit()

    authenticate_as(payment_records["client"])

    response = api_client.post(
        f"/api/payments/{payment.id}/reconcile"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "This payment cannot be reconciled through Xendit."
    )


def test_reconcile_returns_active_session_as_pending(
    api_client, payment_records, monkeypatch
):
    authenticate_as(payment_records["client"])
    monkeypatch.setattr(
        payment_module,
        "retrieve_payment_session",
        lambda session_id: verified_provider_session("ACTIVE"),
    )

    response = api_client.post(
        f"/api/payments/{payment_records['payment'].id}/reconcile"
    )

    assert response.status_code == 200
    assert response.json()["payment_status"] == "pending"
    assert response.json()["processed"] is False


def test_webhook_rejects_invalid_callback_token(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )

    response = api_client.post(
        "/api/webhooks/xendit",
        content=b"not-json",
        headers={"x-callback-token": "wrong-token"},
    )

    # Token validation must happen before the body is parsed.
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid Xendit webhook token."


def test_webhook_ping_is_acknowledged(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )

    response = api_client.post(
        "/api/webhooks/xendit",
        json={"event": "ping"},
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 200
    assert response.json()["received"] is True
    assert "reachable" in response.json()["message"]


def test_webhook_rejects_malformed_json(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )

    response = api_client.post(
        "/api/webhooks/xendit",
        content=b"not-json",
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid webhook payload."


def test_webhook_ignores_unsupported_event(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )

    response = api_client.post(
        "/api/webhooks/xendit",
        json={"event": "some.unsupported.event", "data": {}},
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 200
    assert response.json()["received"] is True
    assert response.json()["processed"] is False


def test_webhook_rejects_mismatch_with_retrieved_provider_session(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )
    monkeypatch.setattr(
        webhook_module,
        "retrieve_payment_session",
        lambda session_id: verified_provider_session(
            "COMPLETED", amount=Decimal("29999.00")
        ),
    )

    response = api_client.post(
        "/api/webhooks/xendit",
        json=webhook_payload(),
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 400
    assert "does not match" in response.json()["detail"]


def test_webhook_uses_retrieved_provider_status_not_event_name(
    api_client, monkeypatch
):
    captured = {}

    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )
    monkeypatch.setattr(
        webhook_module,
        "retrieve_payment_session",
        lambda session_id: verified_provider_session("COMPLETED"),
    )

    def fake_processor(**kwargs):
        captured.update(kwargs)
        return {"received": True, "processed": True}

    monkeypatch.setattr(
        webhook_module,
        "process_verified_payment_session",
        fake_processor,
    )

    # Deliberately send an expired event while Xendit reports COMPLETED.
    response = api_client.post(
        "/api/webhooks/xendit",
        json=webhook_payload("payment_session.expired"),
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 200
    assert captured["session_id"] == "test-session-001"
    assert captured["event_type"] == "payment_session.completed"
    assert response.json()["processed"] is True


def test_reconcile_rejects_missing_checkout_session(
    api_client, db_session, payment_records
):
    payment = payment_records["payment"]
    payment.checkout_session_id = None
    db_session.commit()

    authenticate_as(payment_records["client"])

    response = api_client.post(
        f"/api/payments/{payment.id}/reconcile"
    )

    assert response.status_code == 409
    assert "does not have a saved" in response.json()["detail"]


def test_reconcile_handles_xendit_retrieval_failure(
    api_client, payment_records, monkeypatch
):
    authenticate_as(payment_records["client"])

    def failed_retrieval(session_id):
        raise payment_module.XenditError(
            "Simulated Xendit retrieval failure"
        )

    monkeypatch.setattr(
        payment_module,
        "retrieve_payment_session",
        failed_retrieval,
    )

    response = api_client.post(
        f"/api/payments/{payment_records['payment'].id}/reconcile"
    )

    assert response.status_code == 502
    assert "Unable to retrieve" in response.json()["detail"]


def test_reconcile_rejects_unsupported_provider_status(
    api_client, payment_records, monkeypatch
):
    authenticate_as(payment_records["client"])

    monkeypatch.setattr(
        payment_module,
        "retrieve_payment_session",
        lambda session_id: verified_provider_session("PENDING"),
    )

    response = api_client.post(
        f"/api/payments/{payment_records['payment'].id}/reconcile"
    )

    assert response.status_code == 502
    assert "unsupported checkout status" in response.json()["detail"]
    assert payment_records["payment"].status == "pending"


def test_reconcile_does_not_fund_session_without_provider_payment_id(
    api_client, payment_records, monkeypatch
):
    authenticate_as(payment_records["client"])

    provider_session = verified_provider_session("COMPLETED")
    provider_session["provider_payment_id"] = None

    monkeypatch.setattr(
        payment_module,
        "retrieve_payment_session",
        lambda session_id: provider_session,
    )

    response = api_client.post(
        f"/api/payments/{payment_records['payment'].id}/reconcile"
    )

    assert response.status_code == 502
    assert "completed payment ID" in response.json()["detail"]
    assert payment_records["payment"].status == "pending"


def test_webhook_handles_xendit_retrieval_failure(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )

    def failed_retrieval(session_id):
        raise webhook_module.XenditError(
            "Simulated Xendit retrieval failure"
        )

    monkeypatch.setattr(
        webhook_module,
        "retrieve_payment_session",
        failed_retrieval,
    )

    response = api_client.post(
        "/api/webhooks/xendit",
        json=webhook_payload(),
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 502
    assert "Unable to verify" in response.json()["detail"]


def test_webhook_rejects_boolean_payment_amount(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        webhook_module,
        "verify_webhook_token",
        lambda token: token == "valid-test-token",
    )

    payload = webhook_payload()
    payload["data"]["amount"] = True

    response = api_client.post(
        "/api/webhooks/xendit",
        json=payload,
        headers={"x-callback-token": "valid-test-token"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Invalid Payment Session amount."
    )
