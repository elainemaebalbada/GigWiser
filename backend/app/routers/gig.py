from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.gig import Gig
from app.models.user import User
from app.schemas.gig import GigCreate, GigResponse
from app.core.dependencies import get_current_user, require_roles


router = APIRouter(
    prefix="/api/gigs",
    tags=["Gigs"]
)


@router.post(
    "/",
    response_model=GigResponse,
    status_code=status.HTTP_201_CREATED
)
def create_gig(
    gig_data: GigCreate,
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db)
):
    new_gig = Gig(
        client_id=current_user.id,
        title=gig_data.title,
        description=gig_data.description,
        category=gig_data.category,
        budget=gig_data.budget,
        deadline=gig_data.deadline
    )

    db.add(new_gig)
    db.commit()
    db.refresh(new_gig)

    return new_gig


@router.get(
    "/",
    response_model=list[GigResponse]
)
def get_approved_gigs(
    db: Session = Depends(get_db)
):
    gigs = db.query(Gig).filter(
        Gig.status == "approved"
    ).order_by(Gig.created_at.desc()).all()

    return gigs


@router.get(
    "/my-gigs",
    response_model=list[GigResponse]
)
def get_my_gigs(
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db)
):
    gigs = db.query(Gig).filter(
        Gig.client_id == current_user.id
    ).order_by(Gig.created_at.desc()).all()

    return gigs