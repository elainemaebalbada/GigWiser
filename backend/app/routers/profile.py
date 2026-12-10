import logging
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    status,
    Query,
)
from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
)
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.profile import Profile
from app.models.user import User
from app.models.portfolio import PortfolioItem

from app.schemas.profile import ProfileUpdate, ProfileResponse
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioUpdate,
    PortfolioResponse,
)

from app.core.dependencies import get_current_user
from app.core.config import settings
from app.services.storage import upload_file, delete_file


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/profiles",
    tags=["Profiles"],
)


# =========================================================
# PUBLIC RESPONSE SCHEMAS
# =========================================================

class PublicFreelancerProfileResponse(BaseModel):
    user_id: int
    full_name: str
    username: str | None
    bio: str | None
    location: str | None
    profile_picture_url: str | None
    skills: list[str]
    province_name: str | None
    city_name: str | None
    barangay_name: str | None


class PublicPortfolioResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str | None
    file_url: str
    created_at: object

    model_config = ConfigDict(from_attributes=True)


# =========================================================
# FILE UPLOAD CONFIGURATION
# =========================================================

MAX_PROFILE_PICTURE_SIZE = 5 * 1024 * 1024
MAX_PORTFOLIO_FILE_SIZE = 10 * 1024 * 1024


ALLOWED_IMAGE_TYPES = {
    "image/jpeg": {
        "extension": "jpg",
        "signature": lambda content: content.startswith(b"\xff\xd8\xff"),
    },
    "image/png": {
        "extension": "png",
        "signature": lambda content: content.startswith(
            b"\x89PNG\r\n\x1a\n"
        ),
    },
    "image/webp": {
        "extension": "webp",
        "signature": lambda content: (
            content.startswith(b"RIFF")
            and content[8:12] == b"WEBP"
        ),
    },
}


ALLOWED_PORTFOLIO_FILE_TYPES = {
    **ALLOWED_IMAGE_TYPES,
    "application/pdf": {
        "extension": "pdf",
        "signature": lambda content: content.startswith(b"%PDF-"),
    },
}


# =========================================================
# BROWSE FREELANCERS
# =========================================================

@router.get(
    "/freelancers",
    response_model=list[PublicFreelancerProfileResponse],
)
def get_freelancers(
    search: str | None = Query(default=None, max_length=100),
    skill: str | None = Query(default=None, max_length=50),
    location: str | None = Query(default=None, max_length=150),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "client":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only clients can browse freelancers.",
        )

    query = (
        db.query(User, Profile)
        .join(Profile, Profile.user_id == User.id)
        .filter(User.role == "freelancer")
    )

    # Search by full name or username.
    if search and search.strip():
        search_term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(search_term),
                User.username.ilike(search_term),
            )
        )

    # Filter by skill.
    if skill and skill.strip():
        query = query.filter(
            cast(Profile.skills, String).ilike(
                f"%{skill.strip()}%"
            )
        )

    # Filter by location, barangay, city, or province.
    if location and location.strip():
        location_term = f"%{location.strip()}%"
        query = query.filter(
            or_(
                Profile.location.ilike(location_term),
                Profile.barangay_name.ilike(location_term),
                Profile.city_name.ilike(location_term),
                Profile.province_name.ilike(location_term),
            )
        )

    results = (
        query
        .order_by(User.full_name.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        {
            "user_id": freelancer.id,
            "full_name": freelancer.full_name,
            "username": freelancer.username,
            "bio": profile.bio,
            "location": profile.location,
            "profile_picture_url": profile.profile_picture_url,
            "skills": profile.skills or [],
            "province_name": profile.province_name,
            "city_name": profile.city_name,
            "barangay_name": profile.barangay_name,
        }
        for freelancer, profile in results
    ]


@router.get(
    "/freelancers/{user_id}",
    response_model=PublicFreelancerProfileResponse,
)
def get_public_freelancer_profile(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    freelancer = (
        db.query(User)
        .filter(
            User.id == user_id,
            User.role == "freelancer",
        )
        .first()
    )

    if freelancer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Freelancer not found.",
        )

    profile = (
        db.query(Profile)
        .filter(Profile.user_id == freelancer.id)
        .first()
    )

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Freelancer profile not found.",
        )

    return {
        "user_id": freelancer.id,
        "full_name": freelancer.full_name,
        "username": freelancer.username,
        "bio": profile.bio,
        "location": profile.location,
        "profile_picture_url": profile.profile_picture_url,
        "skills": profile.skills or [],
        "province_name": profile.province_name,
        "city_name": profile.city_name,
        "barangay_name": profile.barangay_name,
    }


@router.get(
    "/freelancers/{user_id}/portfolio",
    response_model=list[PublicPortfolioResponse],
)
def get_public_freelancer_portfolio(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    freelancer = (
        db.query(User)
        .filter(
            User.id == user_id,
            User.role == "freelancer",
        )
        .first()
    )

    if freelancer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Freelancer not found.",
        )

    items = (
        db.query(PortfolioItem)
        .filter(PortfolioItem.user_id == freelancer.id)
        .order_by(PortfolioItem.created_at.desc())
        .all()
    )

    return items


# =========================================================
# PROFILE ENDPOINTS
# =========================================================

@router.get(
    "/me",
    response_model=ProfileResponse,
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = (
        db.query(Profile)
        .filter(Profile.user_id == current_user.id)
        .first()
    )

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please create your profile first.",
        )

    return profile


@router.put(
    "/me",
    response_model=ProfileResponse,
)
def create_or_update_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = (
        db.query(Profile)
        .filter(Profile.user_id == current_user.id)
        .first()
    )

    profile_fields = profile_data.model_dump(exclude_unset=True)

    if profile is None:
        profile = Profile(
            user_id=current_user.id,
            **profile_fields,
        )
        db.add(profile)
    else:
        for field, value in profile_fields.items():
            setattr(profile, field, value)

    try:
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Failed to save profile.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save profile.",
        )

    try:
        db.refresh(profile)
    except Exception:
        logger.exception(
            "Profile was saved, but refreshing the profile failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Profile was saved, but could not be reloaded. "
                "Please refresh your profile."
            ),
        )

    return profile


# =========================================================
# PROFILE PICTURE UPLOAD
# =========================================================

@router.put(
    "/me/picture",
    response_model=ProfileResponse,
)
def upload_profile_picture(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_content = file.file.read(
        MAX_PROFILE_PICTURE_SIZE + 1
    )

    if not file_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select an image to upload.",
        )

    if len(file_content) > MAX_PROFILE_PICTURE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Profile picture must not exceed 5 MB.",
        )

    image_type = ALLOWED_IMAGE_TYPES.get(file.content_type)

    if (
        image_type is None
        or not image_type["signature"](file_content)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only valid JPEG, PNG, and WebP images are allowed.",
        )

    extension = image_type["extension"]

    storage_path = (
        f"{current_user.id}/{uuid4().hex}.{extension}"
    )

    # Upload the new picture.
    try:
        picture_url = upload_file(
            bucket=settings.supabase_profile_bucket,
            storage_path=storage_path,
            file_content=file_content,
            content_type=file.content_type,
        )
    except Exception:
        logger.exception("Profile picture upload failed.")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to upload profile picture. Please try again.",
        )

    old_storage_path = None
    profile = None

    # Protect the database lookup, profile creation, and commit.
    try:
        profile = (
            db.query(Profile)
            .filter(Profile.user_id == current_user.id)
            .first()
        )

        if profile is None:
            profile = Profile(user_id=current_user.id)
            db.add(profile)

        old_storage_path = profile.profile_picture_path

        profile.profile_picture_url = picture_url
        profile.profile_picture_path = storage_path

        db.commit()

    except Exception:
        db.rollback()

        # The database did not commit, so the new upload is unused.
        try:
            delete_file(
                settings.supabase_profile_bucket,
                storage_path,
            )
        except Exception:
            logger.exception(
                "Failed to clean up new profile picture."
            )

        logger.exception(
            "Failed to save profile picture information."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save profile picture.",
        )

    # The database has committed. Never delete the new file
    # if a later refresh operation fails.
    try:
        db.refresh(profile)
    except Exception:
        logger.exception(
            "Profile picture was saved, but refreshing the profile failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Profile picture was saved, but could not be reloaded. "
                "Please refresh your profile."
            ),
        )

    # Delete the previous picture only after the new picture
    # and its database reference have been saved successfully.
    if old_storage_path:
        try:
            delete_file(
                settings.supabase_profile_bucket,
                old_storage_path,
            )
        except Exception:
            logger.exception(
                "Failed to delete previous profile picture."
            )

    return profile


# =========================================================
# PROFILE PICTURE DELETION
# =========================================================

@router.delete(
    "/me/picture",
    status_code=status.HTTP_200_OK,
)
def delete_profile_picture(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = (
        db.query(Profile)
        .filter(Profile.user_id == current_user.id)
        .first()
    )

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found.",
        )

    if not profile.profile_picture_url and not profile.profile_picture_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No profile picture found.",
        )

    storage_path = profile.profile_picture_path

    # Clear the profile picture reference in the database.
    profile.profile_picture_url = None
    profile.profile_picture_path = None

    try:
        db.commit()
    except Exception:
        db.rollback()

        logger.exception(
            "Failed to remove profile picture from database."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to remove profile picture.",
        )

    # Remove the actual image from Supabase Storage.
    if storage_path:
        try:
            delete_file(
                settings.supabase_profile_bucket,
                storage_path,
            )
        except Exception:
            logger.exception(
                "Profile picture reference was removed, but the "
                "Storage file could not be deleted. Manual cleanup may be required."
            )

    return {
        "message": "Profile picture removed successfully."
    }


# =========================================================
# PORTFOLIO ENDPOINTS
# =========================================================

def upload_portfolio_asset(file: UploadFile, user_id: int) -> tuple[str, str]:
    file_content = file.file.read(
        MAX_PORTFOLIO_FILE_SIZE + 1
    )

    if not file_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select a file to upload.",
        )

    if len(file_content) > MAX_PORTFOLIO_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Portfolio file must not exceed 10 MB.",
        )

    # Validate file type and signature.
    file_type = ALLOWED_PORTFOLIO_FILE_TYPES.get(
        file.content_type
    )

    if (
        file_type is None
        or not file_type["signature"](file_content)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only valid JPEG, PNG, WebP, and PDF files are allowed.",
        )

    extension = file_type["extension"]

    storage_path = (
        f"{user_id}/{uuid4().hex}.{extension}"
    )

    # Upload to Supabase Storage.
    try:
        file_url = upload_file(
            bucket=settings.supabase_portfolio_bucket,
            storage_path=storage_path,
            file_content=file_content,
            content_type=file.content_type,
        )
    except Exception:
        logger.exception("Portfolio file upload failed.")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to upload portfolio file. Please try again.",
        )

    return storage_path, file_url


@router.post(
    "/me/portfolio",
    response_model=PortfolioResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_portfolio_item(
    title: str = Form(...),
    description: str | None = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Validate portfolio information.
    try:
        item_data = PortfolioCreate(
            title=title,
            description=description,
        )
    except ValidationError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid portfolio title or description.",
        )

    storage_path, file_url = upload_portfolio_asset(file, current_user.id)

    new_item = PortfolioItem(
        user_id=current_user.id,
        title=item_data.title,
        description=item_data.description,
        file_url=file_url,
        storage_path=storage_path,
    )

    # Save the database record.
    try:
        db.add(new_item)
        db.commit()

    except Exception:
        db.rollback()

        # The database did not commit, so remove the uploaded file.
        try:
            delete_file(
                settings.supabase_portfolio_bucket,
                storage_path,
            )
        except Exception:
            logger.exception(
                "Failed to clean up uploaded portfolio file."
            )

        logger.exception(
            "Failed to save portfolio item."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save portfolio item.",
        )

    # The database has committed. Do not delete the file if
    # refreshing the saved record fails.
    try:
        db.refresh(new_item)
    except Exception:
        logger.exception(
            "Portfolio item was saved, but refreshing it failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Portfolio item was saved, but could not be reloaded. "
                "Please refresh your portfolio."
            ),
        )

    return new_item


@router.get(
    "/me/portfolio",
    response_model=list[PortfolioResponse],
)
def get_my_portfolio(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(PortfolioItem)
        .filter(PortfolioItem.user_id == current_user.id)
        .order_by(PortfolioItem.created_at.desc())
        .all()
    )

    return items


@router.put(
    "/me/portfolio/{item_id}",
    response_model=PortfolioResponse,
)
def update_portfolio_item(
    item_id: int,
    item_data: PortfolioUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(PortfolioItem)
        .filter(
            PortfolioItem.id == item_id,
            PortfolioItem.user_id == current_user.id,
        )
        .first()
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio item not found.",
        )

    update_fields = item_data.model_dump(exclude_unset=True)

    for field, value in update_fields.items():
        setattr(item, field, value)

    try:
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Failed to update portfolio item.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update portfolio item.",
        )

    try:
        db.refresh(item)
    except Exception:
        logger.exception(
            "Portfolio item was updated, but refreshing it failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Portfolio item was updated, but could not be reloaded. "
                "Please refresh your portfolio."
            ),
        )

    return item


@router.put(
    "/me/portfolio/{item_id}/file",
    response_model=PortfolioResponse,
)
def replace_portfolio_file(
    item_id: int,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str | None = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        item_data = PortfolioCreate(title=title, description=description)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid portfolio title or description.",
        ) from exc

    item = (
        db.query(PortfolioItem)
        .filter(PortfolioItem.id == item_id, PortfolioItem.user_id == current_user.id)
        .with_for_update()
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Portfolio item not found.")

    old_path = item.storage_path
    new_path, file_url = upload_portfolio_asset(file, current_user.id)
    item.title = item_data.title
    item.description = item_data.description
    item.storage_path = new_path
    item.file_url = file_url

    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        try:
            delete_file(settings.supabase_portfolio_bucket, new_path)
        except Exception:
            logger.exception("Failed to clean up replacement portfolio file.")
        logger.exception("Failed to save replacement portfolio file.")
        raise HTTPException(status_code=500, detail="Unable to replace portfolio file.") from exc

    if old_path:
        try:
            delete_file(settings.supabase_portfolio_bucket, old_path)
        except Exception:
            logger.exception("Failed to remove previous portfolio file.")
    db.refresh(item)
    return item


@router.delete(
    "/me/portfolio/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_portfolio_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(PortfolioItem)
        .filter(
            PortfolioItem.id == item_id,
            PortfolioItem.user_id == current_user.id,
        )
        .with_for_update()
        .first()
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio item not found.",
        )

    # Save the storage path before deleting the database record.
    storage_path = item.storage_path

    try:
        db.delete(item)
        db.commit()

    except Exception:
        db.rollback()

        logger.exception("Failed to delete portfolio item.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete portfolio item.",
        )

    # Delete the uploaded file after the database deletion succeeds.
    if storage_path:
        try:
            delete_file(
                settings.supabase_portfolio_bucket,
                storage_path,
            )
        except Exception:
            logger.exception(
                "Portfolio record deleted, but its Storage file "
                "could not be deleted. Manual cleanup may be required."
            )

    return None