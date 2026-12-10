from datetime import datetime, timedelta, timezone
import hashlib
import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

from app.database.session import get_db
from app.models.user import User
from app.models.password_reset_token import PasswordResetToken
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    UserUpdate,
    TokenResponse,
    GoogleLogin,
    GoogleRegister,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePasswordRequest,
    MessageResponse,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.core.google_auth import verify_google_token
from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.core.config import settings
from app.services.email import queue_email
from app.services.turnstile import verify_turnstile_token
from app.services.notifications import notify_all_admins


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


# REGISTER
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
def register_user(
    request: Request,
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    verify_turnstile_token(
        user_data.captcha_token,
        request.client.host if request.client else None,
    )

    normalized_email = str(user_data.email).strip().lower()
    normalized_username = user_data.username.strip().lower()

    existing_email = db.query(User).filter(
        func.lower(User.email) == normalized_email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    existing_username = db.query(User).filter(
        func.lower(User.username) == normalized_username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )

    hashed_password = hash_password(user_data.password)

    new_user = User(
        full_name=user_data.full_name,
        username=normalized_username,
        email=normalized_email,
        password_hash=hashed_password,
        role=user_data.role,
        terms_accepted_at=datetime.now(timezone.utc),
        terms_version="1.0",
    )

    try:
        db.add(new_user)
        db.flush()

        notify_all_admins(
            db=db,
            title="New User Registration",
            message=(
                f"{new_user.full_name} registered as a "
                f"{new_user.role.capitalize()}."
            ),
            notification_type="user_registered",
            related_type="user",
            related_id=new_user.id,
        )

        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username is already registered.",
        )

    return new_user


# LOGIN
@router.post(
    "/login",
    response_model=TokenResponse,
)
@limiter.limit("5/minute")
def login_user(
    request: Request,
    user_data: UserLogin,
    db: Session = Depends(get_db),
):
    verify_turnstile_token(
        user_data.captcha_token,
        request.client.host if request.client else None,
    )

    normalized_email = str(user_data.email).strip().lower()

    user = db.query(User).filter(
        func.lower(User.email) == normalized_email
    ).first()

    if not user or not user.password_hash or not verify_password(
        user_data.password, user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role,
            "ver": user.token_version,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# GOOGLE LOGIN
@router.post(
    "/google/login",
    response_model=TokenResponse,
)
@limiter.limit("5/minute")
def google_login(
    request: Request,
    user_data: GoogleLogin,
    db: Session = Depends(get_db),
):
    verify_turnstile_token(
        user_data.captcha_token,
        request.client.host if request.client else None,
    )

    try:
        google_user = verify_google_token(user_data.credential)

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google credential.",
        )

    google_sub = google_user["sub"]
    email = google_user["email"].strip().lower()

    user = db.query(User).filter(
        User.google_sub == google_sub
    ).first()

    if user:
        email_owner = db.query(User).filter(
            func.lower(User.email) == email
        ).first()

        if email_owner and email_owner.id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This Google email belongs to another account.",
            )

    else:
        user = db.query(User).filter(
            func.lower(User.email) == email
        ).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No GigWiser account found. Please register first.",
            )

        if user.google_sub and user.google_sub != google_sub:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This account is already linked to another Google account.",
            )

        user.google_sub = google_sub

        try:
            db.commit()

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This Google account is already linked to another user.",
            )

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role,
            "ver": user.token_version,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# GOOGLE REGISTER
@router.post(
    "/google/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("5/minute")
def google_register(
    request: Request,
    user_data: GoogleRegister,
    db: Session = Depends(get_db),
):
    verify_turnstile_token(
        user_data.captcha_token,
        request.client.host if request.client else None,
    )

    try:
        google_user = verify_google_token(user_data.credential)

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google credential.",
        )

    google_sub = google_user["sub"]
    email = google_user["email"].strip().lower()
    full_name = google_user["name"].strip()

    existing_google = db.query(User).filter(
        User.google_sub == google_sub
    ).first()

    if existing_google:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Google account is already registered. Please log in.",
        )

    existing_email = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email is already registered. Please log in instead.",
        )

    normalized_username = user_data.username.strip().lower()

    existing_username = db.query(User).filter(
        func.lower(User.username) == normalized_username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )

    new_user = User(
        full_name=full_name,
        username=normalized_username,
        email=email,
        password_hash=None,
        google_sub=google_sub,
        role=user_data.role,
        terms_accepted_at=datetime.now(timezone.utc),
        terms_version="1.0",
    )

    try:
        db.add(new_user)
        db.flush()

        notify_all_admins(
            db=db,
            title="New User Registration",
            message=(
                f"{new_user.full_name} registered as a "
                f"{new_user.role.capitalize()} using Google."
            ),
            notification_type="user_registered",
            related_type="user",
            related_id=new_user.id,
        )

        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email, username, or Google account is already registered.",
        )

    access_token = create_access_token(
        data={
            "sub": str(new_user.id),
            "role": new_user.role,
            "ver": new_user.token_version,
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# REQUEST PASSWORD RESET
@router.post(
    "/forgot-password",
    response_model=MessageResponse,
)
@limiter.limit("5/minute")
def forgot_password(
    request: Request,
    user_data: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    normalized_email = str(user_data.email).strip().lower()
    user = db.query(User).filter(
        func.lower(User.email) == normalized_email
    ).first()

    # Always return the same response to avoid revealing registered emails.
    if user is not None and user.password_hash is not None:
        now = datetime.now(timezone.utc)

        # Invalidate any previously issued, unused reset links for this user.
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update(
            {"used_at": now},
            synchronize_session=False,
        )

        raw_token = secrets.token_urlsafe(32)
        token_digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

        reset_token = PasswordResetToken(
            user_id=user.id,
            token_hash=token_digest,
            expires_at=now + timedelta(minutes=30),
        )

        db.add(reset_token)
        db.commit()

        reset_url = (
            f"{settings.frontend_base_url.rstrip('/')}/reset-password"
            f"?token={raw_token}"
        )

        queue_email(
            background_tasks,
            user.email,
            "Reset Your GigWiser Password",
            f"""Hello {user.full_name},


We received a request to reset your GigWiser password.

Use the link below within 30 minutes to choose a new password:
{reset_url}

If you did not request this, you can ignore this email. Your current password will remain unchanged.

GigWiser Team""",
        )

    return {
        "message": "If an account exists for that email, a password reset link has been sent."
    }


# RESET PASSWORD USING A ONE-TIME EMAIL TOKEN
@router.post(
    "/reset-password",
    response_model=MessageResponse,
)
@limiter.limit("5/minute")
def reset_password(
    request: Request,
    user_data: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)

    token_digest = hashlib.sha256(
        user_data.token.encode("utf-8")
    ).hexdigest()

    reset_token = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == token_digest,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .with_for_update()
        .first()
    )

    if reset_token is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid, expired, or already used.",
        )

    user = (
        db.query(User)
        .filter(User.id == reset_token.user_id)
        .with_for_update()
        .first()
    )

    if user is None or user.password_hash is None:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid, expired, or already used.",
        )

    user.password_hash = hash_password(user_data.new_password)
    user.token_version += 1
    reset_token.used_at = now

    # Revoke any other outstanding reset links for this account.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.id != reset_token.id,
        PasswordResetToken.used_at.is_(None),
    ).update(
        {"used_at": now},
        synchronize_session=False,
    )

    db.commit()

    return {"message": "Your password has been reset. Please log in again."}


# CHANGE PASSWORD WHILE AUTHENTICATED
@router.post(
    "/change-password",
    response_model=MessageResponse,
)
@limiter.limit("5/minute")
def change_password(
    request: Request,
    user_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.password_hash is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This account uses Google sign-in and does not have a local password.",
        )

    if not verify_password(
        user_data.current_password, current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if user_data.current_password == user_data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your new password must be different from your current password.",
        )

    now = datetime.now(timezone.utc)

    current_user.password_hash = hash_password(user_data.new_password)
    current_user.token_version += 1

    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == current_user.id,
        PasswordResetToken.used_at.is_(None),
    ).update(
        {"used_at": now},
        synchronize_session=False,
    )

    db.commit()

    return {"message": "Your password has been changed. Please log in again."}


# GET CURRENT ACCOUNT
@router.get(
    "/me",
    response_model=UserResponse,
)
def get_my_account(
    current_user: User = Depends(get_current_user),
):
    return current_user


# UPDATE CURRENT ACCOUNT
@router.put(
    "/me",
    response_model=UserResponse,
)
def update_my_account(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    full_name = user_data.full_name.strip()
    username = user_data.username.strip().lower()

    if len(full_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Full name must contain at least 2 characters.",
        )

    existing_username = db.query(User).filter(
        func.lower(User.username) == username.lower(),
        User.id != current_user.id,
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )

    current_user.full_name = full_name
    current_user.username = username

    try:
        db.commit()
        db.refresh(current_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )

    return current_user