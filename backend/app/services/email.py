
import logging
import smtplib
from email.message import EmailMessage

from fastapi import BackgroundTasks

from app.core.config import settings

logger = logging.getLogger(__name__)


def send_email(recipient: str, subject: str, body: str) -> None:
    """Send an email using the configured SMTP account."""

    if not settings.smtp_host or not settings.smtp_username:
        logger.warning("Email not sent: SMTP configuration is incomplete.")
        return

    if not settings.smtp_password or not settings.smtp_from_email:
        logger.warning("Email not sent: SMTP credentials or sender are missing.")
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = (
        f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    )
    message["To"] = recipient
    message.set_content(body)

    try:
        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=20,
        ) as server:
            if settings.smtp_use_tls:
                server.starttls()

            server.login(
                settings.smtp_username,
                settings.smtp_password,
            )
            server.send_message(message)

        logger.info("Email successfully sent to %s", recipient)

    except Exception:
        logger.exception("Failed to send email to %s", recipient)


def queue_email(
    background_tasks: BackgroundTasks,
    recipient: str | None,
    subject: str,
    body: str,
) -> None:
    """Schedule an email to be sent after the response."""

    if not recipient:
        logger.warning("Email not scheduled: recipient address is missing.")
        return

    background_tasks.add_task(
        send_email,
        recipient,
        subject,
        body,
    )