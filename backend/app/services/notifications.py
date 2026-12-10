from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.user import User


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str,
    related_type: str | None = None,
    related_id: int | None = None,
) -> Notification:
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        related_type=related_type,
        related_id=related_id,
    )

    db.add(notification)

    return notification


def notify_all_admins(
    db: Session,
    title: str,
    message: str,
    notification_type: str,
    related_type: str | None = None,
    related_id: int | None = None,
) -> int:
    admins = (
        db.query(User)
        .filter(User.role == "admin")
        .all()
    )

    for admin in admins:
        create_notification(
            db=db,
            user_id=admin.id,
            title=title,
            message=message,
            notification_type=notification_type,
            related_type=related_type,
            related_id=related_id,
        )

    return len(admins)