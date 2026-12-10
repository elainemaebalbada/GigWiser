from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.contract import Contract
from app.models.contract_message_attachment import ContractMessageAttachment
from app.models.contract_thread import ContractThread
from app.models.portfolio import PortfolioItem
from app.routers import contract_thread, profile
from main import app


def test_ticket_reads_and_writes_use_distinct_methods(
    db_session, payment_records, monkeypatch
):
    client = payment_records["client"]
    freelancer = payment_records["freelancer"]
    bid = payment_records["bid"]

    contract = Contract(
        client_id=client.id,
        freelancer_id=freelancer.id,
        gig_id=bid.gig_id,
        bid_id=bid.id,
        agreed_amount=bid.proposed_price,
        status="funded",
    )
    db_session.add(contract)
    db_session.flush()
    db_session.add(ContractThread(contract_id=contract.id))
    db_session.commit()

    actor = client
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: actor)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db_session)

    path = f"/api/contract-threads/{contract.id}/messages"

    with TestClient(app) as api:
        assert api.get(path).json() == []

        created = api.post(
            path,
            data={
                "message": "Draft ready",
                "external_url": "https://example.test/work",
            },
        )
        assert created.status_code == 201, created.text
        message_id = created.json()["id"]

        paths = ["attachments/first.png", "attachments/second.png"]
        for storage_path in paths:
            db_session.add(
                ContractMessageAttachment(
                    message_id=message_id,
                    file_name=storage_path.rsplit("/", 1)[1],
                    storage_path=storage_path,
                    mime_type="image/png",
                    file_size=64,
                )
            )
        db_session.commit()

        removed = []
        monkeypatch.setattr(
            contract_thread,
            "delete_file",
            lambda *, bucket, storage_path: removed.append(storage_path),
        )

        actor = freelancer
        assert api.get(path).json()[0]["external_url"] == "https://example.test/work"
        assert api.delete(f"{path}/{message_id}").status_code == 404

        actor = client
        assert api.delete(f"{path}/{message_id}").status_code == 204
        assert api.get(path).json() == []
        assert sorted(removed) == sorted(paths)


def test_portfolio_replacement_preserves_item_and_requires_owner(
    db_session, payment_records, monkeypatch
):
    owner = payment_records["freelancer"]
    item = PortfolioItem(
        user_id=owner.id,
        title="Old example",
        file_url="https://example.test/old.pdf",
        storage_path="old.pdf",
    )
    db_session.add(item)
    db_session.commit()

    actor = payment_records["client"]
    removed = []

    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: actor)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db_session)
    monkeypatch.setattr(
        profile, "upload_file", lambda **kwargs: "https://example.test/new.pdf"
    )
    monkeypatch.setattr(profile, "delete_file", lambda bucket, path: removed.append(path))

    path = f"/api/profiles/me/portfolio/{item.id}/file"

    with TestClient(app) as api:
        valid_file = {
            "file": ("new.pdf", b"%PDF-1.7 replacement content", "application/pdf")
        }
        assert api.put(
            path, data={"title": "New example"}, files=valid_file
        ).status_code == 404

        actor = owner
        invalid_file = {"file": ("bad.pdf", b"invalid data", "application/pdf")}
        assert api.put(
            path, data={"title": "New example"}, files=invalid_file
        ).status_code == 400
        assert removed == []

        updated = api.put(path, data={"title": "New example"}, files=valid_file)
        assert updated.status_code == 200, updated.text
        assert updated.json()["id"] == item.id
        assert updated.json()["file_url"] == "https://example.test/new.pdf"
        assert removed == ["old.pdf"]