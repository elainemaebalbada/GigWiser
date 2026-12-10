
from datetime import date
from decimal import Decimal

import pytest
from fastapi import BackgroundTasks
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.cache import clear_cache, get_cache, set_cache
from app.database.base import Base
import app.models  # noqa: F401 - registers all model tables
from app.models.bid import Bid
from app.models.contract import Contract
from app.models.contract_thread import ContractThread
from app.models.gig import Gig
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.processed_webhook_event import ProcessedWebhookEvent
from app.models.user import User
from app.routers import xendit_payment_processor as processor


APPROVED_GIGS_CACHE_KEY = "approved_gigs_with_client_profile"


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def payment_records(db_session):
    client = User(
        full_name="Test Client",
        username="test_client",
        email="client@example.test",
        role="client",
    )

    freelancer = User(
        full_name="Test Freelancer",
        username="test_freelancer",
        email="freelancer@example.test",
        role="freelancer",
    )

    db_session.add_all([client, freelancer])
    db_session.flush()

    gig = Gig(
        client_id=client.id,
        title="Test Gig",
        description="Isolated payment processor test",
        category="Development",
        min_budget=Decimal("10000.00"),
        max_budget=Decimal("40000.00"),
        deadline=date(2027, 1, 31),
        status="approved",
    )

    db_session.add(gig)
    db_session.flush()

    bid = Bid(
        gig_id=gig.id,
        freelancer_id=freelancer.id,
        proposed_price=Decimal("30000.00"),
        proposal="Test proposal",
        status="selected",
    )

    db_session.add(bid)
    db_session.flush()

    payment = Payment(
        bid_id=bid.id,
        client_id=client.id,
        amount=Decimal("30000.00"),
        provider="xendit",
        checkout_session_id="test-session-001",
        checkout_url="https://checkout-staging.xendit.co/test",
        payment_reference="GW-TEST-001",
        idempotency_key="test-idempotency-001",
        status="pending",
    )

    db_session.add(payment)
    db_session.commit()

    return {
        "client": client,
        "freelancer": freelancer,
        "gig": gig,
        "bid": bid,
        "payment": payment,
    }


def make_provider_session(status):
    return {
        "checkout_session_id": "test-session-001",
        "payment_reference": "GW-TEST-001",
        "amount": Decimal("30000.00"),
        "currency": "PHP",
        "status": status,
        "provider_payment_id": (
            "xendit-payment-001" if status == "COMPLETED" else None
        ),
    }


def call_processor(db_session, status):
    return processor.process_verified_payment_session(
        db=db_session,
        background_tasks=BackgroundTasks(),
        session_id="test-session-001",
        event_type=(
            "payment_session.expired"
            if status in {"EXPIRED", "CANCELED"}
            else "payment_session.completed"
        ),
        provider_session=make_provider_session(status),
    )


def test_active_session_does_not_confirm_payment(
    db_session, payment_records
):
    result = call_processor(db_session, "ACTIVE")

    db_session.refresh(payment_records["payment"])
    db_session.refresh(payment_records["bid"])

    assert result["processed"] is False
    assert payment_records["payment"].status == "pending"
    assert payment_records["bid"].status == "selected"
    assert db_session.query(Contract).count() == 0
    assert db_session.query(ProcessedWebhookEvent).count() == 0


@pytest.mark.parametrize("provider_status", ["EXPIRED", "CANCELED"])
def test_expired_or_canceled_session_expires_pending_payment(
    db_session, payment_records, provider_status
):
    result = call_processor(db_session, provider_status)

    db_session.refresh(payment_records["payment"])
    db_session.refresh(payment_records["bid"])

    assert result["processed"] is True
    assert payment_records["payment"].status == "expired"
    assert payment_records["bid"].status == "payment_failed"
    assert db_session.query(Contract).count() == 0
    assert db_session.query(ProcessedWebhookEvent).count() == 1


def test_completed_session_funds_contract_and_records_event(
    db_session, payment_records, monkeypatch
):
    monkeypatch.setattr(
        processor,
        "retrieve_payment",
        lambda payment_id: {
            "payment_id": payment_id,
            "status": "SUCCEEDED",
            "reference_id": "GW-TEST-001",
            "request_amount": Decimal("30000.00"),
            "currency": "PHP",
        },
    )

    monkeypatch.setattr(
        processor,
        "queue_email",
        lambda *args, **kwargs: None,
    )

    result = call_processor(db_session, "COMPLETED")

    db_session.refresh(payment_records["payment"])
    db_session.refresh(payment_records["bid"])
    db_session.refresh(payment_records["gig"])

    contract = db_session.query(Contract).one()

    assert result["processed"] is True
    assert payment_records["payment"].status == "paid"
    assert payment_records["payment"].provider_payment_id == "xendit-payment-001"
    assert payment_records["payment"].contract_id == contract.id
    assert payment_records["bid"].status == "accepted"
    assert payment_records["gig"].status == "in_progress"
    assert contract.status == "funded"
    assert contract.agreed_amount == Decimal("30000.00")

    assert (
        db_session.query(ContractThread)
        .filter_by(contract_id=contract.id)
        .count()
        == 1
    )

    assert db_session.query(Notification).count() == 2
    assert db_session.query(ProcessedWebhookEvent).count() == 1


def test_repeated_completed_event_is_idempotent(
    db_session, payment_records, monkeypatch
):
    monkeypatch.setattr(
        processor,
        "retrieve_payment",
        lambda payment_id: {
            "payment_id": payment_id,
            "status": "SUCCEEDED",
            "reference_id": "GW-TEST-001",
            "request_amount": Decimal("30000.00"),
            "currency": "PHP",
        },
    )

    monkeypatch.setattr(
        processor,
        "queue_email",
        lambda *args, **kwargs: None,
    )

    first_result = call_processor(db_session, "COMPLETED")
    second_result = call_processor(db_session, "COMPLETED")

    assert first_result["processed"] is True
    assert second_result["processed"] is True
    assert "already processed" in second_result["message"].lower()
    assert db_session.query(Contract).count() == 1
    assert db_session.query(ContractThread).count() == 1
    assert db_session.query(Notification).count() == 2
    assert db_session.query(ProcessedWebhookEvent).count() == 1


def test_completed_payment_invalidates_approved_gigs_cache(
    db_session, payment_records, monkeypatch
):
    clear_cache(APPROVED_GIGS_CACHE_KEY)

    set_cache(
        APPROVED_GIGS_CACHE_KEY,
        [
            {
                "id": payment_records["gig"].id,
                "status": "approved",
            }
        ],
        30,
    )

    assert get_cache(APPROVED_GIGS_CACHE_KEY) is not None

    monkeypatch.setattr(
        processor,
        "retrieve_payment",
        lambda payment_id: {
            "payment_id": payment_id,
            "status": "SUCCEEDED",
            "reference_id": "GW-TEST-001",
            "request_amount": Decimal("30000.00"),
            "currency": "PHP",
        },
    )

    monkeypatch.setattr(
        processor,
        "queue_email",
        lambda *args, **kwargs: None,
    )

    try:
        result = call_processor(db_session, "COMPLETED")

        db_session.refresh(payment_records["payment"])
        db_session.refresh(payment_records["gig"])

        assert result["processed"] is True
        assert payment_records["payment"].status == "paid"
        assert payment_records["gig"].status == "in_progress"
        assert get_cache(APPROVED_GIGS_CACHE_KEY) is None

    finally:
        clear_cache(APPROVED_GIGS_CACHE_KEY)
