from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.gig import Gig
from app.models.user import User
from app.schemas.gig import GigResponse, GigApproval
from app.core.dependencies import require_roles


router = APIRouter(
    prefix="/api/admin",
    tags=["Administration"]
)


@router.get(
    "/gigs/pending",
    response_model=list[GigResponse]
)
def get_pending_gigs(
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    gigs = db.query(Gig).filter(
        Gig.status == "pending"
    ).order_by(Gig.created_at.desc()).all()

    return gigs


@router.patch(
    "/gigs/{gig_id}/approval",
    response_model=GigResponse
)
def review_gig(
    gig_id: int,
    approval_data: GigApproval,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    gig = db.query(Gig).filter(
        Gig.id == gig_id
    ).first()

    if gig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig not found."
        )

    if gig.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This gig has already been reviewed."
        )

    gig.status = approval_data.status

    db.commit()
    db.refresh(gig)

    return gig