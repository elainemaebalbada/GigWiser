from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.profile import Profile
from app.models.user import User
from app.schemas.profile import ProfileUpdate, ProfileResponse
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/api/profiles",
    tags=["Profiles"]
)


@router.get(
    "/me",
    response_model=ProfileResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(Profile).filter(
        Profile.user_id == current_user.id
    ).first()

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please create your profile first."
        )

    return profile


@router.put(
    "/me",
    response_model=ProfileResponse
)
def create_or_update_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(Profile).filter(
        Profile.user_id == current_user.id
    ).first()

    profile_fields = profile_data.model_dump(exclude_unset=True)

    if profile is None:
        profile = Profile(
            user_id=current_user.id,
            **profile_fields
        )
        db.add(profile)

    else:
        for field, value in profile_fields.items():
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile