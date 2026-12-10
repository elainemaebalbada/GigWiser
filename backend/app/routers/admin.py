
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, aliased

from app.core.cache import clear_cache
from app.core.dependencies import require_roles
from app.database.session import get_db
from app.core.config import settings

from app.models.user import User
from app.models.profile import Profile
from app.models.gig import Gig
from app.models.contract import Contract
from app.models.payment import Payment
from app.models.payout import Payout
from app.models.contract_thread import ContractThread
from app.models.contract_message import ContractMessage
from app.models.contract_message_attachment import ContractMessageAttachment

from app.schemas.gig import GigResponse, GigApproval

from app.services.storage import create_signed_url
from app.services.notifications import create_notification


router = APIRouter(
    prefix="/api/admin",
    tags=["Administration"],
)


# ============================================================
# PENDING GIGS
# ============================================================

@router.get("/gigs/pending")
def get_pending_gigs(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    pending_gigs = (
        db.query(
            Gig,
            User.full_name,
            Profile.profile_picture_url,
        )
        .join(User, User.id == Gig.client_id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .filter(Gig.status == "pending")
        .order_by(Gig.created_at.desc())
        .all()
    )

    return [
        {
            **GigResponse.model_validate(gig).model_dump(),
            "client_full_name": client_full_name,
            "client_profile_picture_url": profile_picture_url,
        }
        for gig, client_full_name, profile_picture_url in pending_gigs
    ]


# ============================================================
# REVIEW GIG
# ============================================================

@router.patch(
    "/gigs/{gig_id}/approval",
    response_model=GigResponse,
)
def review_gig(
    gig_id: int,
    approval_data: GigApproval,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    gig = (
        db.query(Gig)
        .filter(Gig.id == gig_id)
        .with_for_update()
        .first()
    )

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig not found.",
        )

    if gig.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This gig has already been reviewed.",
        )

    gig.status = approval_data.status

    if approval_data.status == "approved":
        notification_title = "Gig Approved"
        notification_message = (
            f'Your gig "{gig.title}" has been approved by the Admin.'
        )
    else:
        notification_title = "Gig Rejected"
        notification_message = (
            f'Your gig "{gig.title}" has been rejected by the Admin.'
        )

    create_notification(
        db=db,
        user_id=gig.client_id,
        title=notification_title,
        message=notification_message,
        notification_type="gig_reviewed",
        related_type="gig",
        related_id=gig.id,
    )

    db.commit()
    db.refresh(gig)

    clear_cache("approved_gigs_with_client_profile")

    return gig


# ============================================================
# ADMIN DASHBOARD
# ============================================================

@router.get("/dashboard")
def admin_dashboard(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = {
        "total": db.query(User).count(),
        "clients": db.query(User).filter(
            User.role == "client"
        ).count(),
        "freelancers": db.query(User).filter(
            User.role == "freelancer"
        ).count(),
        "admins": db.query(User).filter(
            User.role == "admin"
        ).count(),
    }

    gigs = {
        "total": db.query(Gig).count(),
        "pending": db.query(Gig).filter(
            Gig.status == "pending"
        ).count(),
        "approved": db.query(Gig).filter(
            Gig.status == "approved"
        ).count(),
        "rejected": db.query(Gig).filter(
            Gig.status == "rejected"
        ).count(),
        "in_progress": db.query(Gig).filter(
            Gig.status == "in_progress"
        ).count(),
        "cancelled": db.query(Gig).filter(
            Gig.status == "cancelled"
        ).count(),
    }

    contracts = {
        "total": db.query(Contract).count(),
        "funded": db.query(Contract).filter(
            Contract.status == "funded"
        ).count(),
        "submitted": db.query(Contract).filter(
            Contract.status == "submitted"
        ).count(),
        "approved": db.query(Contract).filter(
            Contract.status == "approved"
        ).count(),
        "ready_for_payout": db.query(Contract).filter(
            Contract.status == "ready_for_payout"
        ).count(),
        "paid_out": db.query(Contract).filter(
            Contract.status == "paid_out"
        ).count(),
    }

    payments = {
        "total": db.query(Payment).count(),
        "paid": db.query(Payment).filter(
            Payment.status == "paid"
        ).count(),
        "pending": db.query(Payment).filter(
            Payment.status == "pending"
        ).count(),
        "expired": db.query(Payment).filter(
            Payment.status == "expired"
        ).count(),
        "paid_amount": (
            db.query(
                func.coalesce(func.sum(Payment.amount), 0)
            )
            .filter(Payment.status == "paid")
            .scalar()
        ),
        "pending_amount": (
            db.query(
                func.coalesce(func.sum(Payment.amount), 0)
            )
            .filter(Payment.status == "pending")
            .scalar()
        ),
    }

    payouts = {
        "total": db.query(Payout).count(),
        "pending": db.query(Payout).filter(
            Payout.status == "pending"
        ).count(),
        "paid": db.query(Payout).filter(
            Payout.status == "paid"
        ).count(),
        "pending_amount": (
            db.query(
                func.coalesce(func.sum(Payout.amount), 0)
            )
            .filter(Payout.status == "pending")
            .scalar()
        ),
        "paid_amount": (
            db.query(
                func.coalesce(func.sum(Payout.amount), 0)
            )
            .filter(Payout.status == "paid")
            .scalar()
        ),
    }

    return {
        "message": "Admin dashboard statistics retrieved successfully.",
        "admin": current_admin.full_name,
        "role": current_admin.role,
        "users": users,
        "gigs": gigs,
        "contracts": contracts,
        "financial": {
            "payments": payments,
            "payouts": payouts,
        },
    }


# ============================================================
# USER MANAGEMENT - SERIALIZER
# ============================================================

def serialize_admin_user(
    user: User,
    profile: Profile | None,
) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "terms_accepted_at": user.terms_accepted_at,
        "terms_version": user.terms_version,
        "profile": {
            "bio": profile.bio if profile else None,
            "location": profile.location if profile else None,
            "profile_picture_url": (
                profile.profile_picture_url if profile else None
            ),
            "skills": (
                profile.skills or [] if profile else []
            ),
            "province_name": (
                profile.province_name if profile else None
            ),
            "city_name": (
                profile.city_name if profile else None
            ),
            "barangay_name": (
                profile.barangay_name if profile else None
            ),
            "created_at": (
                profile.created_at if profile else None
            ),
            "updated_at": (
                profile.updated_at if profile else None
            ),
        },
    }


# ============================================================
# USER MANAGEMENT - LIST USERS
# ============================================================

@router.get("/users")
def get_admin_users(
    search: str | None = None,
    role: str = "all",
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    allowed_roles = {
        "all",
        "client",
        "freelancer",
        "admin",
    }

    if role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user role filter.",
        )

    query = (
        db.query(User, Profile)
        .outerjoin(
            Profile,
            Profile.user_id == User.id,
        )
    )

    if role != "all":
        query = query.filter(User.role == role)

    if search and search.strip():
        search_term = f"%{search.strip()}%"

        query = query.filter(
            or_(
                User.full_name.ilike(search_term),
                User.username.ilike(search_term),
                User.email.ilike(search_term),
            )
        )

    total = query.count()

    users = (
        query
        .order_by(User.full_name.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    stats = {
        "total": db.query(User).count(),
        "clients": db.query(User).filter(
            User.role == "client"
        ).count(),
        "freelancers": db.query(User).filter(
            User.role == "freelancer"
        ).count(),
        "admins": db.query(User).filter(
            User.role == "admin"
        ).count(),
    }

    return {
        "items": [
            serialize_admin_user(user, profile)
            for user, profile in users
        ],
        "total": total,
        "skip": skip,
        "limit": limit,
        "stats": stats,
    }


# ============================================================
# USER MANAGEMENT - VIEW USER DETAILS
# ============================================================

@router.get("/users/{user_id}")
def get_admin_user(
    user_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    result = (
        db.query(User, Profile)
        .outerjoin(
            Profile,
            Profile.user_id == User.id,
        )
        .filter(User.id == user_id)
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    user, profile = result

    return serialize_admin_user(user, profile)


# ============================================================
# ALL GIG REQUESTS
# ============================================================

@router.get("/gigs")
def get_all_admin_gigs(
    search: str | None = None,
    gig_status: str = Query(default="all", alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    allowed_statuses = {
        "all",
        "pending",
        "approved",
        "rejected",
        "in_progress",
        "cancelled",
    }

    if gig_status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid gig status filter.",
        )

    query = (
        db.query(
            Gig,
            User.full_name.label("client_full_name"),
            User.username.label("client_username"),
            Profile.profile_picture_url.label(
                "client_profile_picture_url"
            ),
            Profile.location.label("client_location"),
        )
        .join(User, User.id == Gig.client_id)
        .outerjoin(Profile, Profile.user_id == User.id)
    )

    if gig_status != "all":
        query = query.filter(Gig.status == gig_status)

    if search and search.strip():
        search_term = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Gig.title.ilike(search_term),
                Gig.category.ilike(search_term),
                User.full_name.ilike(search_term),
                User.username.ilike(search_term),
            )
        )

    total = query.count()

    results = (
        query
        .order_by(Gig.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    stats = {
        "total": db.query(Gig).count(),
        "pending": db.query(Gig).filter(
            Gig.status == "pending"
        ).count(),
        "approved": db.query(Gig).filter(
            Gig.status == "approved"
        ).count(),
        "rejected": db.query(Gig).filter(
            Gig.status == "rejected"
        ).count(),
        "in_progress": db.query(Gig).filter(
            Gig.status == "in_progress"
        ).count(),
        "cancelled": db.query(Gig).filter(
            Gig.status == "cancelled"
        ).count(),
    }

    items = []

    for (
        gig,
        client_full_name,
        client_username,
        client_profile_picture_url,
        client_location,
    ) in results:

        gig_data = GigResponse.model_validate(gig).model_dump(
            mode="json"
        )

        items.append({
            **gig_data,
            "client": {
                "full_name": client_full_name,
                "username": client_username,
                "profile_picture_url": client_profile_picture_url,
                "location": client_location,
            },
        })

    return {
        "items": items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "stats": stats,
    }


# ============================================================
# CONTRACT MANAGEMENT - ALL CONTRACTS
# ============================================================

@router.get("/contracts")
def get_admin_contracts(
    search: str | None = None,
    contract_status: str = Query(
        default="all",
        alias="status",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    allowed_statuses = {
        "all",
        "funded",
        "submitted",
        "approved",
        "ready_for_payout",
        "paid_out",
    }

    if contract_status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid contract status filter.",
        )

    Client = aliased(User)
    Freelancer = aliased(User)
    PayoutProcessor = aliased(User)

    ClientProfile = aliased(Profile)
    FreelancerProfile = aliased(Profile)

    query = (
        db.query(
            Contract,
            Gig.title.label("gig_title"),

            Client.full_name.label("client_full_name"),
            Client.username.label("client_username"),
            Client.email.label("client_email"),
            ClientProfile.profile_picture_url.label(
                "client_profile_picture_url"
            ),

            Freelancer.full_name.label("freelancer_full_name"),
            Freelancer.username.label("freelancer_username"),
            Freelancer.email.label("freelancer_email"),
            FreelancerProfile.profile_picture_url.label(
                "freelancer_profile_picture_url"
            ),

            Payment.id.label("payment_id"),
            Payment.status.label("payment_status"),
            Payment.provider.label("payment_provider"),
            Payment.amount.label("payment_amount"),
            Payment.payment_reference,
            Payment.provider_payment_id,
            Payment.paid_at.label("payment_paid_at"),

            Payout.id.label("payout_id"),
            Payout.status.label("payout_status"),
            Payout.payout_method,
            Payout.payout_reference,
            Payout.processed_by,
            PayoutProcessor.full_name.label(
                "payout_processed_by_name"
            ),
            Payout.paid_at.label("payout_paid_at"),
        )
        .join(Gig, Gig.id == Contract.gig_id)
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
        .outerjoin(
            Payment,
            Payment.contract_id == Contract.id,
        )
        .outerjoin(
            Payout,
            Payout.contract_id == Contract.id,
        )
        .outerjoin(
            PayoutProcessor,
            PayoutProcessor.id == Payout.processed_by,
        )
    )

    if contract_status != "all":
        query = query.filter(
            Contract.status == contract_status
        )

    if search and search.strip():
        search_value = search.strip()
        search_term = f"%{search_value}%"

        search_conditions = [
            Gig.title.ilike(search_term),
            Client.full_name.ilike(search_term),
            Client.username.ilike(search_term),
            Client.email.ilike(search_term),
            Freelancer.full_name.ilike(search_term),
            Freelancer.username.ilike(search_term),
            Freelancer.email.ilike(search_term),
        ]

        if search_value.isdigit():
            search_conditions.append(
                Contract.id == int(search_value)
            )

        query = query.filter(or_(*search_conditions))

    total = query.count()

    results = (
        query
        .order_by(Contract.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    stats = {
        "total": db.query(Contract).count(),
        "funded": db.query(Contract).filter(
            Contract.status == "funded"
        ).count(),
        "submitted": db.query(Contract).filter(
            Contract.status == "submitted"
        ).count(),
        "approved": db.query(Contract).filter(
            Contract.status == "approved"
        ).count(),
        "ready_for_payout": db.query(Contract).filter(
            Contract.status == "ready_for_payout"
        ).count(),
        "paid_out": db.query(Contract).filter(
            Contract.status == "paid_out"
        ).count(),
    }

    items = []

    for result in results:
        (
            contract,
            gig_title,

            client_full_name,
            client_username,
            client_email,
            client_profile_picture_url,

            freelancer_full_name,
            freelancer_username,
            freelancer_email,
            freelancer_profile_picture_url,

            payment_id,
            payment_status,
            payment_provider,
            payment_amount,
            payment_reference,
            provider_payment_id,
            payment_paid_at,

            payout_id,
            payout_status,
            payout_method,
            payout_reference,
            processed_by,
            payout_processed_by_name,
            payout_paid_at,
        ) = result

        items.append({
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
                "id": contract.gig_id,
                "title": gig_title,
            },

            "client": {
                "id": contract.client_id,
                "full_name": client_full_name,
                "username": client_username,
                "email": client_email,
                "profile_picture_url": client_profile_picture_url,
            },

            "freelancer": {
                "id": contract.freelancer_id,
                "full_name": freelancer_full_name,
                "username": freelancer_username,
                "email": freelancer_email,
                "profile_picture_url": freelancer_profile_picture_url,
            },

            "payment": (
                {
                    "id": payment_id,
                    "status": payment_status,
                    "provider": payment_provider,
                    "amount": payment_amount,
                    "payment_reference": payment_reference,
                    "provider_payment_id": provider_payment_id,
                    "paid_at": payment_paid_at,
                }
                if payment_id is not None
                else None
            ),

            "payout": (
                {
                    "id": payout_id,
                    "status": payout_status,
                    "payout_method": payout_method,
                    "payout_reference": payout_reference,
                    "processed_by": processed_by,
                    "processed_by_user": (
                        {
                            "id": processed_by,
                            "full_name": payout_processed_by_name,
                        }
                        if processed_by is not None
                        else None
                    ),
                    "paid_at": payout_paid_at,
                }
                if payout_id is not None
                else None
            ),
        })

    return {
        "items": items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "stats": stats,
    }


# ============================================================
# TICKET MONITORING - LIST THREADS
# ============================================================

@router.get("/tickets")
def get_admin_tickets(
    search: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    Client = aliased(User)
    Freelancer = aliased(User)

    ClientProfile = aliased(Profile)
    FreelancerProfile = aliased(Profile)

    latest_message_subquery = (
        db.query(
            ContractMessage.thread_id.label("thread_id"),
            func.max(
                ContractMessage.created_at
            ).label("last_message_at"),
        )
        .group_by(ContractMessage.thread_id)
        .subquery()
    )

    query = (
        db.query(
            ContractThread,
            Contract,
            Gig.title.label("gig_title"),

            Client.full_name.label("client_name"),
            Client.username.label("client_username"),
            Client.email.label("client_email"),
            ClientProfile.profile_picture_url.label(
                "client_profile_picture_url"
            ),

            Freelancer.full_name.label("freelancer_name"),
            Freelancer.username.label("freelancer_username"),
            Freelancer.email.label("freelancer_email"),
            FreelancerProfile.profile_picture_url.label(
                "freelancer_profile_picture_url"
            ),

            latest_message_subquery.c.last_message_at,
        )
        .join(
            Contract,
            Contract.id == ContractThread.contract_id,
        )
        .join(
            Gig,
            Gig.id == Contract.gig_id,
        )
        .join(
            Client,
            Client.id == Contract.client_id,
        )
        .join(
            Freelancer,
            Freelancer.id == Contract.freelancer_id,
        )
        .outerjoin(
            ClientProfile,
            ClientProfile.user_id == Client.id,
        )
        .outerjoin(
            FreelancerProfile,
            FreelancerProfile.user_id == Freelancer.id,
        )
        .outerjoin(
            latest_message_subquery,
            latest_message_subquery.c.thread_id == ContractThread.id,
        )
    )

    if search and search.strip():
        search_value = search.strip()
        search_term = f"%{search_value}%"

        search_conditions = [
            Gig.title.ilike(search_term),
            Client.full_name.ilike(search_term),
            Client.username.ilike(search_term),
            Client.email.ilike(search_term),
            Freelancer.full_name.ilike(search_term),
            Freelancer.username.ilike(search_term),
            Freelancer.email.ilike(search_term),
        ]

        if search_value.isdigit():
            search_id = int(search_value)
            search_conditions.extend([
                ContractThread.id == search_id,
                Contract.id == search_id,
            ])

        query = query.filter(or_(*search_conditions))

    total = query.count()

    results = (
        query
        .order_by(
            func.coalesce(
                latest_message_subquery.c.last_message_at,
                ContractThread.updated_at,
            ).desc()
        )
        .offset(skip)
        .limit(limit)
        .all()
    )

    thread_ids = [
        thread.id
        for thread, *_ in results
    ]

    message_counts = {}
    attachment_counts = {}
    latest_messages = {}

    if thread_ids:
        message_count_rows = (
            db.query(
                ContractMessage.thread_id,
                func.count(ContractMessage.id),
            )
            .filter(
                ContractMessage.thread_id.in_(thread_ids)
            )
            .group_by(ContractMessage.thread_id)
            .all()
        )

        message_counts = dict(message_count_rows)

        attachment_count_rows = (
            db.query(
                ContractMessage.thread_id,
                func.count(ContractMessageAttachment.id),
            )
            .join(
                ContractMessage,
                ContractMessage.id == ContractMessageAttachment.message_id,
            )
            .filter(
                ContractMessage.thread_id.in_(thread_ids)
            )
            .group_by(ContractMessage.thread_id)
            .all()
        )

        attachment_counts = dict(attachment_count_rows)

        messages = (
            db.query(ContractMessage)
            .filter(
                ContractMessage.thread_id.in_(thread_ids)
            )
            .order_by(
                ContractMessage.created_at.desc(),
                ContractMessage.id.desc(),
            )
            .all()
        )

        sender_ids = list({
            message.sender_id
            for message in messages
        })

        senders = {}

        if sender_ids:
            senders = {
                user.id: user.full_name
                for user in (
                    db.query(User)
                    .filter(User.id.in_(sender_ids))
                    .all()
                )
            }

        for message in messages:
            if message.thread_id not in latest_messages:
                latest_messages[message.thread_id] = {
                    "id": message.id,
                    "sender_id": message.sender_id,
                    "sender_name": senders.get(
                        message.sender_id,
                        "Unknown",
                    ),
                    "message": message.message,
                    "external_url": message.external_url,
                    "created_at": message.created_at,
                }

    items = []

    for result in results:
        (
            thread,
            contract,
            gig_title,

            client_name,
            client_username,
            client_email,
            client_profile_picture_url,

            freelancer_name,
            freelancer_username,
            freelancer_email,
            freelancer_profile_picture_url,

            last_message_at,
        ) = result

        items.append({
            "id": thread.id,
            "contract_id": contract.id,
            "created_at": thread.created_at,
            "updated_at": thread.updated_at,
            "last_activity_at": (
                last_message_at or thread.updated_at
            ),
            "message_count": message_counts.get(thread.id, 0),
            "attachment_count": attachment_counts.get(thread.id, 0),
            "latest_message": latest_messages.get(thread.id),

            "contract": {
                "id": contract.id,
                "status": contract.status,
                "agreed_amount": contract.agreed_amount,
            },

            "gig": {
                "id": contract.gig_id,
                "title": gig_title,
            },

            "client": {
                "id": contract.client_id,
                "full_name": client_name,
                "username": client_username,
                "email": client_email,
                "profile_picture_url": client_profile_picture_url,
            },

            "freelancer": {
                "id": contract.freelancer_id,
                "full_name": freelancer_name,
                "username": freelancer_username,
                "email": freelancer_email,
                "profile_picture_url": freelancer_profile_picture_url,
            },
        })

    stats = {
        "total_threads": db.query(ContractThread).count(),
        "total_messages": db.query(ContractMessage).count(),
        "total_attachments": db.query(
            ContractMessageAttachment
        ).count(),
        "threads_with_messages": (
            db.query(ContractThread.id)
            .join(
                ContractMessage,
                ContractMessage.thread_id == ContractThread.id,
            )
            .distinct()
            .count()
        ),
    }

    return {
        "items": items,
        "total": total,
        "skip": skip,
        "limit": limit,
        "stats": stats,
    }


# ============================================================
# TICKET MONITORING - VIEW THREAD DETAILS
# ============================================================

@router.get("/tickets/{thread_id}")
def get_admin_ticket_details(
    thread_id: int,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    Client = aliased(User)
    Freelancer = aliased(User)

    ClientProfile = aliased(Profile)
    FreelancerProfile = aliased(Profile)

    result = (
        db.query(
            ContractThread,
            Contract,
            Gig.title.label("gig_title"),

            Client.full_name.label("client_name"),
            Client.username.label("client_username"),
            Client.email.label("client_email"),
            ClientProfile.profile_picture_url.label(
                "client_profile_picture_url"
            ),

            Freelancer.full_name.label("freelancer_name"),
            Freelancer.username.label("freelancer_username"),
            Freelancer.email.label("freelancer_email"),
            FreelancerProfile.profile_picture_url.label(
                "freelancer_profile_picture_url"
            ),
        )
        .join(
            Contract,
            Contract.id == ContractThread.contract_id,
        )
        .join(
            Gig,
            Gig.id == Contract.gig_id,
        )
        .join(
            Client,
            Client.id == Contract.client_id,
        )
        .join(
            Freelancer,
            Freelancer.id == Contract.freelancer_id,
        )
        .outerjoin(
            ClientProfile,
            ClientProfile.user_id == Client.id,
        )
        .outerjoin(
            FreelancerProfile,
            FreelancerProfile.user_id == Freelancer.id,
        )
        .filter(ContractThread.id == thread_id)
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig Ticket Thread not found.",
        )

    (
        thread,
        contract,
        gig_title,

        client_name,
        client_username,
        client_email,
        client_profile_picture_url,

        freelancer_name,
        freelancer_username,
        freelancer_email,
        freelancer_profile_picture_url,
    ) = result

    messages = (
        db.query(
            ContractMessage,
            User.full_name,
            User.role,
        )
        .join(
            User,
            User.id == ContractMessage.sender_id,
        )
        .filter(
            ContractMessage.thread_id == thread.id
        )
        .order_by(
            ContractMessage.created_at.asc(),
            ContractMessage.id.asc(),
        )
        .all()
    )

    message_ids = [
        message.id
        for message, _, _ in messages
    ]

    attachments_by_message = {}

    if message_ids:
        attachments = (
            db.query(ContractMessageAttachment)
            .join(
                ContractMessage,
                ContractMessage.id == ContractMessageAttachment.message_id,
            )
            .filter(
                ContractMessage.id.in_(message_ids)
            )
            .order_by(
                ContractMessageAttachment.created_at.asc()
            )
            .all()
        )

        for attachment in attachments:
            try:
                signed_url = create_signed_url(
                    bucket=settings.supabase_contract_attachments_bucket,
                    storage_path=attachment.storage_path,
                    expires_in=300,
                )
            except Exception:
                signed_url = None

            attachments_by_message.setdefault(
                attachment.message_id,
                [],
            ).append({
                "id": attachment.id,
                "file_name": attachment.file_name,
                "mime_type": attachment.mime_type,
                "file_size": attachment.file_size,
                "created_at": attachment.created_at,
                "download_url": signed_url,
            })

    message_items = []

    for message, sender_name, sender_role in messages:
        message_items.append({
            "id": message.id,
            "thread_id": message.thread_id,
            "sender_id": message.sender_id,
            "sender_name": sender_name,
            "sender_role": sender_role,
            "message": message.message,
            "external_url": message.external_url,
            "created_at": message.created_at,
            "attachments": attachments_by_message.get(
                message.id,
                [],
            ),
        })

    return {
        "id": thread.id,
        "contract_id": contract.id,
        "created_at": thread.created_at,
        "updated_at": thread.updated_at,

        "contract": {
            "id": contract.id,
            "status": contract.status,
            "agreed_amount": contract.agreed_amount,
        },

        "gig": {
            "id": contract.gig_id,
            "title": gig_title,
        },

        "client": {
            "id": contract.client_id,
            "full_name": client_name,
            "username": client_username,
            "email": client_email,
            "profile_picture_url": client_profile_picture_url,
        },

        "freelancer": {
            "id": contract.freelancer_id,
            "full_name": freelancer_name,
            "username": freelancer_username,
            "email": freelancer_email,
            "profile_picture_url": freelancer_profile_picture_url,
        },

        "messages": message_items,
    }
