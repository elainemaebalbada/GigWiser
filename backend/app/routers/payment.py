from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.payment import Payment
from app.models.contract import Contract
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentResponse
from app.core.dependencies import require_roles


router = APIRouter(
    prefix="/api/payments",
    tags=["Payments"]
)


@router.post(
    "/",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_payment(
    payment_data: PaymentCreate,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db)
):
    # Find the contract
    contract = db.query(Contract).filter(
        Contract.id == payment_data.contract_id,
        Contract.client_id == current_user.id
    ).first()

    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found or you do not own this contract."
        )

    # Check whether the contract is awaiting payment
    if contract.payment_status != "unpaid":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This contract is not awaiting payment."
        )

    # Prevent duplicate payment records
    existing_payment = db.query(Payment).filter(
        Payment.contract_id == contract.id
    ).first()

    if existing_payment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A payment record already exists for this contract."
        )

    # Create a pending payment using the agreed contract amount
    new_payment = Payment(
        contract_id=contract.id,
        client_id=current_user.id,
        amount=contract.agreed_amount
    )

    db.add(new_payment)
    db.commit()
    db.refresh(new_payment)

    return new_payment


@router.get(
    "/my-payments",
    response_model=list[PaymentResponse]
)
def get_my_payments(
    current_user: User = Depends(require_roles("client", "freelancer")),
    db: Session = Depends(get_db)
):
    # Retrieve payments associated with the user's contracts
    payments = db.query(Payment).join(
        Contract,
        Payment.contract_id == Contract.id
    ).filter(
        (Contract.client_id == current_user.id) |
        (Contract.freelancer_id == current_user.id)
    ).order_by(
        Payment.created_at.desc()
    ).all()

    return payments