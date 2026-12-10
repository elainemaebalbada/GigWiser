from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.contract import Contract
from app.models.user import User
from app.routers import payout
from main import app


def test_payout_requires_private_per_contract_confirmation(
    db_session, payment_records, monkeypatch
):
    bid = payment_records["bid"]
    client = payment_records["client"]
    freelancer = payment_records["freelancer"]
    admin = User(
        full_name="Payout Admin",
        username="payout_admin",
        email="payout-admin@example.test",
        role="admin",
    )
    contract = Contract(
        client_id=client.id,
        freelancer_id=freelancer.id,
        gig_id=bid.gig_id,
        bid_id=bid.id,
        agreed_amount=bid.proposed_price,
        status="ready_for_payout",
        ready_for_payout_at=datetime.now(timezone.utc),
    )
    db_session.add_all([admin, contract])
    db_session.commit()

    actor = admin
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: actor)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db_session)
    monkeypatch.setattr(payout, "queue_email", lambda *args, **kwargs: None)

    path = f"/api/payouts/{contract.id}/gcash"
    record_path = f"/api/admin/payouts/{contract.id}/process"
    recipient = {"account_name": "Test Recipient", "mobile_number": "09123456789"}
    record = {"payout_method": "GCash", "payout_reference": "DEMO-001"}

    with TestClient(app) as api:
        assert api.get("/api/admin/payouts/ready").json()[0]["gcash"] is None
        assert api.post(record_path, json=record).status_code == 409

        actor = client
        assert api.put(path, json=recipient).status_code == 403

        actor = freelancer
        requests = api.get("/api/payouts/requests").json()
        assert requests["requests"][0]["confirmed"] is None
        assert requests["previous"] is None
        assert api.put(path, json={**recipient, "mobile_number": "123"}).status_code == 422
        assert api.put(path, json=recipient).json() == recipient
        assert api.put(path, json=recipient).status_code == 200
        assert api.put(path, json={**recipient, "mobile_number": "09987654321"}).status_code == 409

        actor = admin
        assert api.get("/api/admin/payouts/ready").json()[0]["gcash"] == recipient
        notifications = api.get("/api/notifications/").json()
        assert [item["notification_type"] for item in notifications] == ["payout_details_confirmed"]
        assert recipient["mobile_number"] not in notifications[0]["message"]
        processed = api.post(record_path, json=record)
        assert processed.status_code == 201, processed.text

        actor = freelancer
        requests = api.get("/api/payouts/requests").json()
        assert requests == {"requests": [], "previous": recipient}