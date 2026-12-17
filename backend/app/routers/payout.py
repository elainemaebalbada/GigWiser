from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    status,
)
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.core.limiter import limiter
from app.database.session import get_db
from app.models.contract import Contract
from app.models.gig import Gig
from app.models.payout import Payout
from app.models.user import User
from app.schemas.payout import (
    AdminPayoutContractResponse,
    AdminPayoutResponse,
    FreelancerPayoutResponse,
    FreelancerPayoutRequests,
    GCashDetails,
    PayoutProcess,
)
from app.services.email import queue_email
from app.services.notifications import create_notification, notify_all_admins


# ADMIN PAYOUT ROUTER
router = APIRouter(
    prefix="/api/admin/payouts",
    tags=["Admin Payouts"],
)


# FREELANCER PAYOUT ROUTER
freelancer_router = APIRouter(
    prefix="/api/payouts",
    tags=["Freelancer Payouts"],
)


def confirmed_gcash(contract: Contract) -> GCashDetails | None:
    if contract.gcash_account_name and contract.gcash_mobile_number:
        return GCashDetails(
            account_name=contract.gcash_account_name,
            mobile_number=contract.gcash_mobile_number,
        )
    return None


def previous_gcash(db: Session, freelancer_id: int) -> GCashDetails | None:
    previous = (
        db.query(Contract)
        .filter(
            Contract.freelancer_id == freelancer_id,
            Contract.status == "paid_out",
            Contract.gcash_account_name.is_not(None),
            Contract.gcash_mobile_number.is_not(None),
        )
        .order_by(Contract.paid_out_at.desc(), Contract.id.desc())
        .first()
    )
    return confirmed_gcash(previous) if previous else None


# ADMIN RESPONSE HELPERS

def build_admin_contract_response(
    contract: Contract,
    freelancer: User,
    gig: Gig,
):
    return {
        "id": contract.id,
        "gig_id": contract.gig_id,
        "bid_id": contract.bid_id,
        "client_id": contract.client_id,
        "freelancer_id": contract.freelancer_id,
        "agreed_amount": contract.agreed_amount,
        "status": contract.status,
        "gcash": confirmed_gcash(contract) if contract.status == "ready_for_payout" else None,
        "deliverable_url": contract.deliverable_url,
        "submitted_at": contract.submitted_at,
        "approved_at": contract.approved_at,
        "ready_for_payout_at": contract.ready_for_payout_at,
        "paid_out_at": contract.paid_out_at,
        "created_at": contract.created_at,
        "updated_at": contract.updated_at,
        "freelancer": {
            "id": freelancer.id,
            "full_name": freelancer.full_name,
            "username": freelancer.username,
        },
        "gig": {
            "id": gig.id,
            "title": gig.title,
        },
    }


def build_admin_payout_response(
    payout: Payout,
    freelancer: User,
    gig: Gig,
):
    return {
        "id": payout.id,
        "contract_id": payout.contract_id,
        "freelancer_id": payout.freelancer_id,
        "processed_by": payout.processed_by,
        "amount": payout.amount,
        "payout_method": payout.payout_method,
        "payout_reference": payout.payout_reference,
        "status": payout.status,
        "notes": payout.notes,
        "paid_at": payout.paid_at,
        "created_at": payout.created_at,
        "updated_at": payout.updated_at,
        "freelancer": {
            "id": freelancer.id,
            "full_name": freelancer.full_name,
            "username": freelancer.username,
        },
        "gig": {
            "id": gig.id,
            "title": gig.title,
        },
    }


# GET CLIENT-APPROVED CONTRACTS
@router.get(
    "/approved",
    response_model=list[AdminPayoutContractResponse],
)
def get_approved_contracts(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    contracts = (
        db.query(Contract, User, Gig)
        .join(
            User,
            User.id == Contract.freelancer_id,
        )
        .join(
            Gig,
            Gig.id == Contract.gig_id,
        )
        .filter(
            Contract.status == "approved",
        )
        .order_by(Contract.approved_at.asc())
        .all()
    )

    return [
        build_admin_contract_response(
            contract,
            freelancer,
            gig,
        )
        for contract, freelancer, gig in contracts
    ]


# MARK AN APPROVED CONTRACT AS READY FOR PAYOUT
@router.post(
    "/{contract_id}/ready",
    response_model=AdminPayoutContractResponse,
)
@limiter.limit("5/minute")
def mark_contract_ready_for_payout(
    contract_id: int,
    background_tasks: BackgroundTasks,
    request: Request,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    contract = (
        db.query(Contract)
        .filter(Contract.id == contract_id)
        .with_for_update()
        .first()
    )

    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found.",
        )

    if contract.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only approved contracts can be marked ready for payout.",
        )

    contract.status = "ready_for_payout"
    contract.ready_for_payout_at = datetime.now(timezone.utc)

    try:
        # Notify the Freelancer within the same transaction.
        create_notification(
            db=db,
            user_id=contract.freelancer_id,
            title="Contract Ready for Payout",
            message=(
                f'Your contract #{contract.id} is now ready for payout. '
                f"Amount: PHP {contract.agreed_amount:,.2f}. "
                "Confirm your GCash details on the Earnings page for this payout."
            ),
            notification_type="contract_ready_for_payout",
            related_type="contract",
            related_id=contract.id,
        )

        db.commit()
        db.refresh(contract)

    except Exception:
        db.rollback()
        raise

    freelancer = (
        db.query(User)
        .filter(User.id == contract.freelancer_id)
        .first()
    )

    gig = (
        db.query(Gig)
        .filter(Gig.id == contract.gig_id)
        .first()
    )

    if freelancer:
        queue_email(
            background_tasks,
            freelancer.email,
            "Gig Ready for Payout - GigWiser",
            f"""Hello {freelancer.full_name},

Your approved contract has been marked Ready for Payout by the GigWiser administrator.

Contract ID: {contract.id}
Amount: PHP {contract.agreed_amount:,.2f}
Status: Ready for Payout

Your payout is now awaiting manual processing.

Thank you,
GigWiser Team
""",
        )

    if freelancer is None or gig is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve contract payout details.",
        )

    return build_admin_contract_response(
        contract,
        freelancer,
        gig,
    )


# GET CONTRACTS READY FOR PAYOUT
@router.get(
    "/ready",
    response_model=list[AdminPayoutContractResponse],
)
def get_contracts_ready_for_payout(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    contracts = (
        db.query(Contract, User, Gig)
        .join(
            User,
            User.id == Contract.freelancer_id,
        )
        .join(
            Gig,
            Gig.id == Contract.gig_id,
        )
        .outerjoin(
            Payout,
            Payout.contract_id == Contract.id,
        )
        .filter(
            Contract.status == "ready_for_payout",
            Payout.id.is_(None),
        )
        .order_by(Contract.ready_for_payout_at.asc())
        .all()
    )

    return [
        build_admin_contract_response(
            contract,
            freelancer,
            gig,
        )
        for contract, freelancer, gig in contracts
    ]


# GET PAYOUT HISTORY (ADMIN)
@router.get(
    "",
    response_model=list[AdminPayoutResponse],
)
def get_payout_history(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    payouts = (
        db.query(Payout, User, Gig)
        .join(
            User,
            User.id == Payout.freelancer_id,
        )
        .join(
            Contract,
            Contract.id == Payout.contract_id,
        )
        .join(
            Gig,
            Gig.id == Contract.gig_id,
        )
        .order_by(Payout.created_at.desc())
        .all()
    )

    return [
        build_admin_payout_response(
            payout,
            freelancer,
            gig,
        )
        for payout, freelancer, gig in payouts
    ]


# PROCESS MANUAL FREELANCER PAYOUT
@router.post(
    "/{contract_id}/process",
    response_model=AdminPayoutResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
def process_payout(
    contract_id: int,
    payout_data: PayoutProcess,
    background_tasks: BackgroundTasks,
    request: Request,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    contract = (
        db.query(Contract)
        .filter(Contract.id == contract_id)
        .with_for_update()
        .first()
    )

    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found.",
        )

    if contract.status != "ready_for_payout":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only contracts ready for payout can be processed.",
        )

    if confirmed_gcash(contract) is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The freelancer must confirm GCash details for this payout first.",
        )

    if payout_data.payout_method.casefold() != "gcash":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Use GCash for this payout.",
        )

    existing_payout = (
        db.query(Payout)
        .filter(Payout.contract_id == contract.id)
        .first()
    )

    if existing_payout is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A payout record already exists for this contract.",
        )

    payout_method = payout_data.payout_method.strip()
    payout_reference = payout_data.payout_reference.strip()
    notes = payout_data.notes.strip() if payout_data.notes else None

    if not payout_method or not payout_reference:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Payout method and reference number cannot be blank.",
        )

    if notes == "":
        notes = None

    paid_at = datetime.now(timezone.utc)

    payout = Payout(
        contract_id=contract.id,
        freelancer_id=contract.freelancer_id,
        processed_by=current_admin.id,
        amount=contract.agreed_amount,
        payout_method=payout_method,
        payout_reference=payout_reference,
        status="paid",
        notes=notes,
        paid_at=paid_at,
    )

    contract.status = "paid_out"
    contract.paid_out_at = paid_at

    gig = db.get(Gig, contract.gig_id)
    if gig is not None:
        gig.status = "completed"

    try:
        db.add(payout)

        # Generate the payout ID before creating its notification.
        db.flush()

        # Notify the Freelancer within the same transaction.
        create_notification(
            db=db,
            user_id=contract.freelancer_id,
            title="Payout Processed",
            message=(
                f"Your payout for contract #{contract.id} "
                f"has been successfully processed. "
                f"Amount: PHP {payout.amount:,.2f}. "
                f"Method: {payout.payout_method}. "
                f"Reference: {payout.payout_reference}."
            ),
            notification_type="payout_processed",
            related_type="payout",
            related_id=payout.id,
        )

        db.commit()
        db.refresh(payout)

    except Exception:
        db.rollback()
        raise

    # NOTIFY FREELANCER AFTER SUCCESSFUL PAYOUT RECORDING
    freelancer = (
        db.query(User)
        .filter(User.id == contract.freelancer_id)
        .first()
    )

    gig = (
        db.query(Gig)
        .filter(Gig.id == contract.gig_id)
        .first()
    )

    if freelancer:
        queue_email(
            background_tasks,
            freelancer.email,
            "Payout Processed - GigWiser",
            f"""Hello {freelancer.full_name},

Your payout has been successfully processed by the GigWiser administrator.

Contract ID: {contract.id}
Amount: PHP {payout.amount:,.2f}
Payout Method: {payout.payout_method}
Reference Number: {payout.payout_reference}
Status: Paid Out

Thank you for using GigWiser!

Best regards,
GigWiser Team
""",
        )

    if freelancer is None or gig is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Payout was recorded, but its display details could not be retrieved.",
        )

    return build_admin_payout_response(
        payout,
        freelancer,
        gig,
    )


@freelancer_router.get("/requests", response_model=FreelancerPayoutRequests)
def get_payout_requests(
    freelancer: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    contracts = (
        db.query(Contract, Gig.title)
        .join(Gig, Gig.id == Contract.gig_id)
        .filter(
            Contract.freelancer_id == freelancer.id,
            Contract.status == "ready_for_payout",
        )
        .order_by(Contract.ready_for_payout_at, Contract.id)
        .all()
    )

    return {
        "requests": [
            {
                "id": contract.id,
                "gig_title": title,
                "amount": contract.agreed_amount,
                "confirmed": confirmed_gcash(contract),
            }
            for contract, title in contracts
        ],
        "previous": previous_gcash(db, freelancer.id),
    }


@freelancer_router.put("/{contract_id}/gcash", response_model=GCashDetails)
@limiter.limit("10/minute")
def confirm_gcash(
    contract_id: int,
    details: GCashDetails,
    request: Request,
    freelancer: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    contract = (
        db.query(Contract)
        .filter(Contract.id == contract_id, Contract.freelancer_id == freelancer.id)
        .with_for_update()
        .first()
    )
    if contract is None:
        raise HTTPException(status_code=404, detail="Contract not found.")

    if contract.status != "ready_for_payout":
        raise HTTPException(status_code=409, detail="This contract is not ready for payout.")

    existing = confirmed_gcash(contract)
    if existing is not None:
        if existing == details:
            return existing
        raise HTTPException(status_code=409, detail="GCash details are already confirmed for this payout.")

    contract.gcash_account_name = details.account_name
    contract.gcash_mobile_number = details.mobile_number
    notify_all_admins(
        db=db,
        title="GCash Details Confirmed",
        message=f"Contract #{contract.id} is ready for manual payout.",
        notification_type="payout_details_confirmed",
        related_type="contract",
        related_id=contract.id,
    )
    db.commit()
    return details


# GET THE LOGGED-IN FREELANCER'S PAYOUT HISTORY
@freelancer_router.get(
    "/my-payouts",
    response_model=list[FreelancerPayoutResponse],
)
def get_my_payouts(
    current_freelancer: User = Depends(require_roles("freelancer")),
    db: Session = Depends(get_db),
):
    payouts = (
        db.query(Payout)
        .filter(
            Payout.freelancer_id == current_freelancer.id
        )
        .order_by(Payout.created_at.desc())
        .all()
    )

    return payouts