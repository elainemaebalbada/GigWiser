from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
import app.models  # noqa: F401
from app.models.bid import Bid
from app.models.gig import Gig
from app.models.payment import Payment
from app.models.user import User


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
