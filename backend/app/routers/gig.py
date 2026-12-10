from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.core.cache import get_cache, set_cache
from app.core.dependencies import require_roles
from app.core.limiter import limiter
from app.database.session import get_db
from app.models.bid import Bid
from app.models.gig import Gig
from app.models.profile import Profile
from app.models.user import User
from app.schemas.gig import (
    ApprovedGigResponse,
    GigCreate,
    GigResponse,
    GigUpdate,
)
from app.services.notifications import notify_all_admins


router = APIRouter(
    prefix="/api/gigs",
    tags=["Gigs"],
)

APPROVED_GIGS_CACHE_KEY = "approved_gigs_with_client_profile"
APPROVED_GIGS_CACHE_TTL = 30


# CREATE GIG
@router.post(
    "/",
    response_model=GigResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
def create_gig(
    gig_data: GigCreate,
    request: Request,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    new_gig = Gig(
        client_id=current_user.id,
        title=gig_data.title,
        description=gig_data.description,
        category=gig_data.category,
        min_budget=gig_data.min_budget,
        max_budget=gig_data.max_budget,
        deadline=gig_data.deadline,
    )

    db.add(new_gig)
    db.flush()

    notify_all_admins(
        db=db,
        title="Gig Awaiting Approval",
        message=f'{current_user.full_name} submitted "{new_gig.title}" for review.',
        notification_type="gig_awaiting_approval",
        related_type="gig",
        related_id=new_gig.id,
    )

    db.commit()
    db.refresh(new_gig)

    return new_gig


# GET APPROVED GIGS
@router.get(
    "/",
    response_model=list[ApprovedGigResponse],
)
def get_approved_gigs(
    db: Session = Depends(get_db),
):
    cached_gigs = get_cache(APPROVED_GIGS_CACHE_KEY)

    if cached_gigs is not None:
        return cached_gigs

    gigs_with_client_info = (
        db.query(
            Gig,
            func.count(Bid.id).label("bid_count"),
            User.full_name.label("client_full_name"),
            User.username.label("client_username"),
            Profile.profile_picture_url.label("client_picture"),
            Profile.location.label("client_location"),
        )
        .join(
            User,
            User.id == Gig.client_id,
        )
        .outerjoin(
            Profile,
            Profile.user_id == User.id,
        )
        .outerjoin(
            Bid,
            and_(
                Bid.gig_id == Gig.id,
                Bid.status != "withdrawn",
            ),
        )
        .filter(Gig.status == "approved")
        .group_by(
            Gig.id,
            User.full_name,
            User.username,
            Profile.profile_picture_url,
            Profile.location,
        )
        .order_by(Gig.created_at.desc())
        .all()
    )

    gigs_data = []

    for (
        gig,
        bid_count,
        client_full_name,
        client_username,
        client_picture,
        client_location,
    ) in gigs_with_client_info:

        gig_data = GigResponse.model_validate(gig).model_dump(
            mode="json"
        )

        gigs_data.append({
            **gig_data,
            "bid_count": bid_count,
            "client": {
                "full_name": client_full_name,
                "username": client_username,
                "profile_picture_url": client_picture,
                "location": client_location,
            },
        })

    set_cache(
        APPROVED_GIGS_CACHE_KEY,
        gigs_data,
        APPROVED_GIGS_CACHE_TTL,
    )

    return gigs_data


# GET CURRENT CLIENT'S GIGS
@router.get(
    "/my-gigs",
    response_model=list[GigResponse],
)
def get_my_gigs(
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    gigs = (
        db.query(Gig)
        .filter(Gig.client_id == current_user.id)
        .order_by(Gig.created_at.desc())
        .all()
    )

    return gigs


# UPDATE GIG
@router.put(
    "/{gig_id}",
    response_model=GigResponse,
)
@limiter.limit("10/minute")
def update_gig(
    gig_id: int,
    gig_data: GigUpdate,
    request: Request,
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
            detail="Gig not found.",
        )

    if gig.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending gigs can be edited.",
        )

    gig.title = gig_data.title
    gig.description = gig_data.description
    gig.category = gig_data.category
    gig.min_budget = gig_data.min_budget
    gig.max_budget = gig_data.max_budget
    gig.deadline = gig_data.deadline

    db.commit()
    db.refresh(gig)

    return gig


# CANCEL GIG
@router.patch(
    "/{gig_id}/cancel",
    response_model=GigResponse,
)
@limiter.limit("10/minute")
def cancel_gig(
    gig_id: int,
    request: Request,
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
            detail="Gig not found.",
        )

    if gig.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending gigs can be cancelled.",
        )

    gig.status = "cancelled"

    db.commit()
    db.refresh(gig)

    return gig