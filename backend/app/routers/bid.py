from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    status,
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.session import get_db
from app.models.bid import Bid
from app.models.contract import Contract
from app.models.gig import Gig
from app.models.payment import Payment
from app.models.user import User
from app.schemas.bid import (
    BidCreate,
    BidUpdate,
    BidResponse,
    BidDecision,
    MyBidResponse,
)
from app.core.cache import clear_cache
from app.core.dependencies import require_roles
from app.core.limiter import limiter
from app.services.email import queue_email
from app.services.notifications import create_notification


router = APIRouter(
    prefix="/api/bids",
    tags=["Bids"],
)


# CREATE BID
@router.post(
    "/",
    response_model=BidResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
def create_bid(
    bid_data: BidCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    gig = (
        db.query(Gig)
        .filter(
            Gig.id == bid_data.gig_id,
            Gig.status == "approved",
        )
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approved gig not found.",
        )

    if gig.client_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot bid on your own gig.",
        )

    existing_bid = (
        db.query(Bid)
        .filter(
            Bid.gig_id == bid_data.gig_id,
            Bid.freelancer_id == current_user.id,
        )
        .first()
    )

    if existing_bid:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already submitted a bid for this gig.",
        )

    if not (gig.min_budget <= bid_data.proposed_price <= gig.max_budget):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Proposed price must be within the gig's minimum and maximum budget.",
        )

    new_bid = Bid(
        gig_id=bid_data.gig_id,
        freelancer_id=current_user.id,
        proposed_price=bid_data.proposed_price,
        proposal=bid_data.proposal,
        status="pending",
    )

    db.add(new_bid)

    try:
        db.flush()

        create_notification(
            db=db,
            user_id=gig.client_id,
            title="New Bid Received",
            message=(
                f'{current_user.full_name} submitted a bid for your '
                f'"{gig.title}" gig.'
            ),
            notification_type="new_bid",
            related_type="bid",
            related_id=new_bid.id,
        )

        db.commit()

    except IntegrityError:
        db.rollback()

        duplicate_bid = (
            db.query(Bid)
            .filter(
                Bid.gig_id == bid_data.gig_id,
                Bid.freelancer_id == current_user.id,
            )
            .first()
        )

        if duplicate_bid:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already submitted a bid for this gig.",
            )

        raise

    db.refresh(new_bid)

    clear_cache("approved_gigs_with_client_profile")

    client = db.query(User).filter(
        User.id == gig.client_id
    ).first()

    if client:
        queue_email(
            background_tasks,
            client.email,
            "New Bid Received - GigWiser",
            f"""Hello {client.full_name},

A freelancer has submitted a bid on your gig.

Gig: {gig.title}
Freelancer: {current_user.full_name}
Proposed Price: PHP {new_bid.proposed_price:,.2f}

Log in to GigWiser to review the bid.

Thank you,
GigWiser Team
""",
        )

    return new_bid


# GET FREELANCER'S BIDS
@router.get(
    "/my-bids",
    response_model=list[MyBidResponse],
)
def get_my_bids(
    current_user: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    bid_rows = (
        db.query(Bid, Gig)
        .join(Gig, Gig.id == Bid.gig_id)
        .filter(Bid.freelancer_id == current_user.id)
        .order_by(Bid.created_at.desc())
        .all()
    )

    return [
        {
            **BidResponse.model_validate(bid).model_dump(),
            "gig_title": gig.title,
            "gig": gig,
        }
        for bid, gig in bid_rows
    ]


# GET BIDS FOR A CLIENT'S GIG
@router.get(
    "/gig/{gig_id}",
    response_model=list[BidResponse],
)
def get_gig_bids(
    gig_id: int,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    gig = (
        db.query(Gig)
        .filter(
            Gig.id == gig_id,
            Gig.client_id == current_user.id,
        )
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig not found or you do not own this gig.",
        )

    bids = (
        db.query(Bid)
        .filter(Bid.gig_id == gig_id)
        .order_by(Bid.created_at.desc())
        .all()
    )

    return bids


# EDIT OWN PENDING BID
@router.patch(
    "/{bid_id}",
    response_model=BidResponse,
)
@limiter.limit("10/minute")
def update_bid(
    bid_id: int,
    bid_data: BidUpdate,
    request: Request,
    current_user: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    existing_bid = (
        db.query(Bid)
        .filter(
            Bid.id == bid_id,
            Bid.freelancer_id == current_user.id,
        )
        .first()
    )

    if existing_bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found.",
        )

    gig = (
        db.query(Gig)
        .filter(Gig.id == existing_bid.gig_id)
        .with_for_update()
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated gig not found.",
        )

    bid = (
        db.query(Bid)
        .filter(
            Bid.id == bid_id,
            Bid.freelancer_id == current_user.id,
        )
        .with_for_update()
        .first()
    )

    if bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found.",
        )

    if bid.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending bids can be edited.",
        )

    if gig.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bids can only be edited while the gig is approved.",
        )

    existing_payment = (
        db.query(Payment)
        .filter(Payment.bid_id == bid.id)
        .first()
    )

    if existing_payment is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This bid already has a payment attempt and cannot be edited.",
        )

    existing_contract = (
        db.query(Contract)
        .filter(Contract.bid_id == bid.id)
        .first()
    )

    if existing_contract is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This bid already has a contract and cannot be edited.",
        )

    update_fields = bid_data.model_dump(exclude_unset=True)

    if "proposed_price" in update_fields:
        proposed_price = update_fields["proposed_price"]

        if not (gig.min_budget <= proposed_price <= gig.max_budget):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Proposed price must be within the gig's minimum and maximum budget.",
            )

    for field, value in update_fields.items():
        setattr(bid, field, value)

    db.commit()
    db.refresh(bid)

    return bid


# WITHDRAW OWN PENDING BID
@router.patch(
    "/{bid_id}/withdraw",
    response_model=BidResponse,
)
@limiter.limit("10/minute")
def withdraw_bid(
    bid_id: int,
    request: Request,
    current_user: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    existing_bid = (
        db.query(Bid)
        .filter(
            Bid.id == bid_id,
            Bid.freelancer_id == current_user.id,
        )
        .first()
    )

    if existing_bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found.",
        )

    gig = (
        db.query(Gig)
        .filter(Gig.id == existing_bid.gig_id)
        .with_for_update()
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated gig not found.",
        )

    bid = (
        db.query(Bid)
        .filter(
            Bid.id == bid_id,
            Bid.freelancer_id == current_user.id,
        )
        .with_for_update()
        .first()
    )

    if bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found.",
        )

    if bid.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending bids can be withdrawn.",
        )

    if gig.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bids can only be withdrawn while the gig is approved.",
        )

    existing_payment = (
        db.query(Payment)
        .filter(Payment.bid_id == bid.id)
        .first()
    )

    if existing_payment is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This bid has a payment attempt and cannot be withdrawn.",
        )

    existing_contract = (
        db.query(Contract)
        .filter(Contract.bid_id == bid.id)
        .first()
    )

    if existing_contract is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This bid already has a contract and cannot be withdrawn.",
        )

    bid.status = "withdrawn"

    db.commit()
    db.refresh(bid)

    clear_cache("approved_gigs_with_client_profile")

    return bid


# SELECT OR REJECT A BID
@router.patch(
    "/{bid_id}/decision",
    response_model=BidResponse,
)
@limiter.limit("5/minute")
def decide_on_bid(
    bid_id: int,
    decision_data: BidDecision,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    bid = (
        db.query(Bid)
        .filter(Bid.id == bid_id)
        .first()
    )

    if bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found.",
        )

    gig = (
        db.query(Gig)
        .filter(
            Gig.id == bid.gig_id,
            Gig.client_id == current_user.id,
        )
        .with_for_update()
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to manage this bid.",
        )

    if gig.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bids can only be managed for approved gigs.",
        )

    existing_contract = (
        db.query(Contract)
        .filter(Contract.gig_id == gig.id)
        .first()
    )

    if existing_contract:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A contract already exists for this gig.",
        )

    # REJECT BID
    if decision_data.status == "rejected":
        if bid.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending bids can be rejected.",
            )

        bid.status = "rejected"

        create_notification(
            db=db,
            user_id=bid.freelancer_id,
            title="Bid Rejected",
            message=(
                f'Your bid for the gig "{gig.title}" '
                f'was not selected by the Client.'
            ),
            notification_type="bid_rejected",
            related_type="bid",
            related_id=bid.id,
        )

        db.commit()
        db.refresh(bid)

        freelancer = db.query(User).filter(
            User.id == bid.freelancer_id
        ).first()

        if freelancer:
            queue_email(
                background_tasks,
                freelancer.email,
                "Bid Update - GigWiser",
                f"""Hello {freelancer.full_name},

Your bid for the following gig was not selected by the client.

Gig: {gig.title}
Proposed Price: PHP {bid.proposed_price:,.2f}

You can browse other opportunities and submit bids for available gigs.

GigWiser Team""",
            )

        return bid

    # SELECT BID
    if bid.status not in ("pending", "payment_failed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending or payment-failed bids can be selected.",
        )

    payment_attempts = (
        db.query(Payment)
        .filter(Payment.bid_id == bid.id)
        .with_for_update()
        .order_by(Payment.created_at.desc())
        .all()
    )

    if any(payment.status != "expired" for payment in payment_attempts):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This bid has a pending, successful, or unresolved "
                "payment attempt. It cannot be selected again yet."
            ),
        )

    active_payment = (
        db.query(Payment)
        .join(Bid, Payment.bid_id == Bid.id)
        .filter(
            Bid.gig_id == gig.id,
            Payment.status == "pending",
        )
        .with_for_update()
        .first()
    )

    if active_payment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Another checkout session is still pending. "
                "Resolve or expire that checkout before selecting another bid."
            ),
        )

    selected_bids = (
        db.query(Bid)
        .filter(
            Bid.gig_id == gig.id,
            Bid.status == "selected",
            Bid.id != bid.id,
        )
        .with_for_update()
        .all()
    )

    for selected_bid in selected_bids:
        selected_payments = (
            db.query(Payment)
            .filter(Payment.bid_id == selected_bid.id)
            .with_for_update()
            .all()
        )

        if not selected_payments:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Another bid is already selected, but its checkout "
                    "has not been initiated."
                ),
            )

        if any(payment.status != "expired" for payment in selected_payments):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Another bid has an active, successful, or unresolved "
                    "payment attempt."
                ),
            )

        selected_bid.status = "payment_failed"

    bid.status = "selected"

    db.commit()
    db.refresh(bid)

    return bid