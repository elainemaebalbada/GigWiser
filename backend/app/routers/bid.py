from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.bid import Bid
from app.models.gig import Gig
from app.models.user import User
from app.schemas.bid import BidCreate, BidResponse, BidDecision
from app.core.dependencies import require_roles


router = APIRouter(
    prefix="/api/bids",
    tags=["Bids"]
)


@router.post(
    "/",
    response_model=BidResponse,
    status_code=status.HTTP_201_CREATED
)
def create_bid(
    bid_data: BidCreate,
    current_user: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db)
):
    # Check whether the gig exists and is approved
    gig = db.query(Gig).filter(
        Gig.id == bid_data.gig_id,
        Gig.status == "approved"
    ).first()

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approved gig not found."
        )

    # Prevent freelancers from bidding on their own gigs
    if gig.client_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot bid on your own gig."
        )

    # Prevent duplicate bids on the same gig
    existing_bid = db.query(Bid).filter(
        Bid.gig_id == bid_data.gig_id,
        Bid.freelancer_id == current_user.id
    ).first()

    if existing_bid:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already submitted a bid for this gig."
        )

    new_bid = Bid(
        gig_id=bid_data.gig_id,
        freelancer_id=current_user.id,
        proposed_price=bid_data.proposed_price,
        proposal=bid_data.proposal
    )

    db.add(new_bid)
    db.commit()
    db.refresh(new_bid)

    return new_bid


@router.get(
    "/my-bids",
    response_model=list[BidResponse]
)
def get_my_bids(
    current_user: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db)
):
    bids = db.query(Bid).filter(
        Bid.freelancer_id == current_user.id
    ).order_by(Bid.created_at.desc()).all()

    return bids


@router.get(
    "/gig/{gig_id}",
    response_model=list[BidResponse]
)
def get_gig_bids(
    gig_id: int,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db)
):
    gig = db.query(Gig).filter(
        Gig.id == gig_id,
        Gig.client_id == current_user.id
    ).first()

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig not found or you do not own this gig."
        )

    bids = db.query(Bid).filter(
        Bid.gig_id == gig_id
    ).order_by(Bid.created_at.desc()).all()

    return bids


@router.patch(
    "/{bid_id}/decision",
    response_model=BidResponse
)
def decide_on_bid(
    bid_id: int,
    decision_data: BidDecision,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db)
):
    # Find the bid
    bid = db.query(Bid).filter(
        Bid.id == bid_id
    ).first()

    if bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found."
        )

    # Check whether the client owns the gig
    gig = db.query(Gig).filter(
        Gig.id == bid.gig_id,
        Gig.client_id == current_user.id
    ).first()

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to manage this bid."
        )

    # Only pending bids can be reviewed
    if bid.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This bid has already been reviewed."
        )

    # Prevent accepting another bid if one is already accepted
    if decision_data.status == "accepted":
        accepted_bid = db.query(Bid).filter(
            Bid.gig_id == bid.gig_id,
            Bid.status == "accepted"
        ).first()

        if accepted_bid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A freelancer has already been selected for this gig."
            )

        # Accept the selected bid
        bid.status = "accepted"

        # Automatically reject the other pending bids
        db.query(Bid).filter(
            Bid.gig_id == bid.gig_id,
            Bid.id != bid.id,
            Bid.status == "pending"
        ).update(
            {"status": "rejected"},
            synchronize_session=False
        )

    else:
        bid.status = "rejected"

    db.commit()
    db.refresh(bid)

    return bid