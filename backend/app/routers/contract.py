
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    status,
)
from sqlalchemy import or_
from sqlalchemy.orm import Session, aliased

from app.core.dependencies import require_roles
from app.core.limiter import limiter
from app.database.session import get_db
from app.models.bid import Bid
from app.models.contract import Contract
from app.models.gig import Gig
from app.models.profile import Profile
from app.models.user import User
from app.schemas.contract import ContractResponse, ContractSubmit
from app.services.email import queue_email
from app.services.notifications import (
    create_notification,
    notify_all_admins,
)


router = APIRouter(
    prefix="/api/contracts",
    tags=["Contracts"],
)


# ============================================================
# GET CURRENT USER'S CONTRACTS WITH RELATED DETAILS
# ============================================================

@router.get(
    "/my-contracts",
    response_model=list[ContractResponse],
)
def get_my_contracts(
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    Client = aliased(User)
    Freelancer = aliased(User)

    ClientProfile = aliased(Profile)
    FreelancerProfile = aliased(Profile)

    results = (
        db.query(
            Contract,
            Gig,
            Bid,
            Client,
            Freelancer,
            ClientProfile.profile_picture_url.label(
                "client_profile_picture_url"
            ),
            FreelancerProfile.profile_picture_url.label(
                "freelancer_profile_picture_url"
            ),
        )
        .join(Gig, Gig.id == Contract.gig_id)
        .join(Bid, Bid.id == Contract.bid_id)
        .join(Client, Client.id == Contract.client_id)
        .join(Freelancer, Freelancer.id == Contract.freelancer_id)
        .outerjoin(
            ClientProfile,
            ClientProfile.user_id == Client.id,
        )
        .outerjoin(
            FreelancerProfile,
            FreelancerProfile.user_id == Freelancer.id,
        )
        .filter(
            or_(
                Contract.client_id == current_user.id,
                Contract.freelancer_id == current_user.id,
            )
        )
        .order_by(Contract.created_at.desc())
        .all()
    )

    contracts = []

    for result in results:
        (
            contract,
            gig,
            bid,
            client,
            freelancer,
            client_profile_picture_url,
            freelancer_profile_picture_url,
        ) = result

        contracts.append({
            "id": contract.id,
            "gig_id": contract.gig_id,
            "bid_id": contract.bid_id,
            "client_id": contract.client_id,
            "freelancer_id": contract.freelancer_id,
            "agreed_amount": contract.agreed_amount,
            "status": contract.status,
            "deliverable_url": contract.deliverable_url,
            "submitted_at": contract.submitted_at,
            "approved_at": contract.approved_at,
            "ready_for_payout_at": contract.ready_for_payout_at,
            "paid_out_at": contract.paid_out_at,
            "created_at": contract.created_at,
            "updated_at": contract.updated_at,

            "gig": {
                "id": gig.id,
                "title": gig.title,
                "category": gig.category,
                "deadline": gig.deadline,
                "status": gig.status,
            },

            "bid": {
                "id": bid.id,
                "proposed_price": bid.proposed_price,
                "proposal": bid.proposal,
                "status": bid.status,
                "created_at": bid.created_at,
            },

            "client": {
                "id": client.id,
                "full_name": client.full_name,
                "username": client.username,
                "profile_picture_url": client_profile_picture_url,
            },

            "freelancer": {
                "id": freelancer.id,
                "full_name": freelancer.full_name,
                "username": freelancer.username,
                "profile_picture_url": freelancer_profile_picture_url,
            },
        })

    return contracts


# ============================================================
# FREELANCER SUBMITS OR RESUBMITS FINAL DELIVERABLE
# ============================================================

@router.post(
    "/{contract_id}/submit",
    response_model=ContractResponse,
)
@limiter.limit("5/minute")
def submit_deliverable(
    contract_id: int,
    submission: ContractSubmit,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(
        require_roles("freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = (
        db.query(Contract)
        .filter(
            Contract.id == contract_id,
            Contract.freelancer_id == current_user.id,
        )
        .with_for_update()
        .first()
    )

    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found.",
        )

    if contract.status not in ("funded", "submitted"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Deliverables can only be submitted or updated while the contract is funded or awaiting client approval.",
        )

    is_resubmission = contract.status == "submitted"

    contract.deliverable_url = submission.deliverable_url
    contract.status = "submitted"
    contract.submitted_at = datetime.now(timezone.utc)

    if is_resubmission:
        notification_title = "Deliverable Resubmitted"
        notification_message = (
            f'{current_user.full_name} submitted an updated deliverable '
            f'for your gig contract #{contract.id}.'
        )
        notification_type = "deliverable_resubmitted"
    else:
        notification_title = "Deliverable Submitted"
        notification_message = (
            f'{current_user.full_name} submitted the completed work '
            f'for your gig contract #{contract.id}.'
        )
        notification_type = "deliverable_submitted"

    create_notification(
        db=db,
        user_id=contract.client_id,
        title=notification_title,
        message=notification_message,
        notification_type=notification_type,
        related_type="contract",
        related_id=contract.id,
    )

    db.commit()
    db.refresh(contract)

    client = (
        db.query(User)
        .filter(User.id == contract.client_id)
        .first()
    )

    if client:
        if is_resubmission:
            subject = "Updated Deliverable Submitted - GigWiser"
            message = f"""Hello {client.full_name},

The freelancer has submitted an updated deliverable for your gig.

Contract ID: {contract.id}
Freelancer: {current_user.full_name}
Updated Deliverable Link: {contract.deliverable_url}

Please log in to GigWiser to review the latest version. You may discuss any additional changes through the Gig Ticket Thread or approve the work when satisfied.

Thank you,
GigWiser Team
"""
        else:
            subject = "Deliverable Submitted - GigWiser"
            message = f"""Hello {client.full_name},

The freelancer has submitted the completed work for your gig.

Contract ID: {contract.id}
Freelancer: {current_user.full_name}
Deliverable Link: {contract.deliverable_url}

Please log in to GigWiser to review the submitted work. You may discuss any necessary revisions through the Gig Ticket Thread before approving the final deliverable.

Thank you,
GigWiser Team
"""

        queue_email(
            background_tasks,
            client.email,
            subject,
            message,
        )

    return contract


# ============================================================
# CLIENT APPROVES FINAL DELIVERABLE
# ============================================================

@router.patch(
    "/{contract_id}/approve",
    response_model=ContractResponse,
)
@limiter.limit("5/minute")
def approve_deliverable(
    contract_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(
        require_roles("client")
    ),
    db: Session = Depends(get_db),
):
    contract = (
        db.query(Contract)
        .filter(
            Contract.id == contract_id,
            Contract.client_id == current_user.id,
        )
        .with_for_update()
        .first()
    )

    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found.",
        )

    if contract.status != "submitted":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only submitted contracts can be approved.",
        )

    contract.status = "approved"
    contract.approved_at = datetime.now(timezone.utc)

    create_notification(
        db=db,
        user_id=contract.freelancer_id,
        title="Deliverable Approved",
        message=(
            f'The Client approved your submitted work for contract '
            f'#{contract.id}. It is now awaiting administrator review '
            f'before payout.'
        ),
        notification_type="deliverable_approved",
        related_type="contract",
        related_id=contract.id,
    )

    notify_all_admins(
        db=db,
        title="Contract Awaiting Payout Review",
        message=(
            f'Contract #{contract.id} has been approved by the Client '
            f'and is awaiting administrator review.'
        ),
        notification_type="contract_awaiting_payout_review",
        related_type="contract",
        related_id=contract.id,
    )

    db.commit()
    db.refresh(contract)

    freelancer = (
        db.query(User)
        .filter(User.id == contract.freelancer_id)
        .first()
    )

    if freelancer:
        queue_email(
            background_tasks,
            freelancer.email,
            "Gig Approved - Awaiting Payout Readiness - GigWiser",
            f"""Hello {freelancer.full_name},

The client has approved your submitted work.

Contract ID: {contract.id}
Approved Amount: PHP {contract.agreed_amount:,.2f}
Status: Approved

The contract is now awaiting administrator review before it can be marked Ready for Payout.

Thank you,
GigWiser Team
""",
        )

    return contract
