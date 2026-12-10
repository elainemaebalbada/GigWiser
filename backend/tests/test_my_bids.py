from fastapi.testclient import TestClient

from app.core.cache import clear_cache
from app.core.dependencies import get_current_user
from app.database.session import get_db
from main import app


def test_my_bids_keeps_gig_details_after_funding(db_session, payment_records, monkeypatch):
    freelancer = payment_records["freelancer"]
    gig = payment_records["gig"]
    bid = payment_records["bid"]
    gig.status = "in_progress"
    bid.status = "accepted"
    db_session.commit()

    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: freelancer)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db_session)
    clear_cache("approved_gigs_with_client_profile")
    try:
        with TestClient(app) as api:
            response = api.get("/api/bids/my-bids")
            assert response.status_code == 200, response.text
            entry, = response.json()
            assert entry["gig_title"] == gig.title
            assert entry["gig"]["description"] == gig.description
            assert entry["gig"]["status"] == "in_progress"
            assert api.get("/api/gigs/").json() == []
    finally:
        clear_cache("approved_gigs_with_client_profile")