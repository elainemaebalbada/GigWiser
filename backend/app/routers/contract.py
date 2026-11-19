from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.contract import Contract
from app.models.bid import Bid
from app.models.gig import Gig
from app.models.user import User
from app.schemas.contract import ContractCreate, ContractResponse
from app.core.dependencies import require_roles


router = APIRouter(
    prefix="/api/contracts",
    tags=["Contracts"]
)


@router.post(
    "/",
    response_model=ContractResponse,
    status_code=status.HTTP_201_CREATED
)
def create_contract(
    contract_data: ContractCreate,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db)
):
    # Find the selected bid
    bid = db.query(Bid).filter(
        Bid.id == contract_data.bid_id
    ).first()

    if bid is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found."
        )

    # Only accepted bids can become contracts
    if bid.status != "accepted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only accepted bids can be converted into contracts."
        )

    # Verify that the client owns the gig
    gig = db.query(Gig).filter(
        Gig.id == bid.gig_id,
        Gig.client_id == current_user.id
    ).first()

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create a contract for this gig."
        )

    # Prevent multiple contracts for the same gig
    existing_contract = db.query(Contract).filter(
        Contract.gig_id == gig.id
    ).first()

    if existing_contract:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A contract already exists for this gig."
        )

    # Create the contract using the accepted bid details
    new_contract = Contract(
        gig_id=bid.gig_id,
        bid_id=bid.id,
        client_id=current_user.id,
        freelancer_id=bid.freelancer_id,
        agreed_amount=bid.proposed_price
    )

    db.add(new_contract)
    db.commit()
    db.refresh(new_contract)

    return new_contract


@router.get(
    "/my-contracts",
    response_model=list[ContractResponse]
)
def get_my_contracts(
    current_user: User = Depends(require_roles("client", "freelancer")),
    db: Session = Depends(get_db)
):
    contracts = db.query(Contract).filter(
        (Contract.client_id == current_user.id) |
        (Contract.freelancer_id == current_user.id)
    ).order_by(Contract.created_at.desc()).all()

    return contracts