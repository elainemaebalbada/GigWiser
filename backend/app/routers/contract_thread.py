
import logging
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    File,
    Form,
    UploadFile,
    Request,
    Response,
    status,
)
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import require_roles
from app.core.limiter import limiter
from app.database.session import get_db

from app.models.contract import Contract
from app.models.contract_thread import ContractThread
from app.models.contract_message import ContractMessage
from app.models.contract_message_attachment import ContractMessageAttachment
from app.models.user import User

from app.schemas.contract_thread import ContractThreadResponse
from app.schemas.contract_message import (
    ContractMessageCreate,
    ContractMessageResponse,
)
from app.schemas.contract_message_attachment import (
    ContractMessageAttachmentResponse,
)

from app.services.storage import (
    upload_private_file,
    create_signed_url,
    delete_file,
)

from app.services.notifications import create_notification


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/contract-threads",
    tags=["Gig Ticket Threads"],
)


# =========================================================
# FILE CONFIGURATION
# =========================================================

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB per attachment
MAX_ATTACHMENTS_PER_MESSAGE = 5
MAX_TOTAL_ATTACHMENT_SIZE = 20 * 1024 * 1024  # 20 MB per message

ALLOWED_FILE_TYPES = {
    "image/jpeg": {
        "extension": ".jpg",
        "signature": lambda content: content.startswith(b"\xff\xd8\xff"),
    },
    "image/png": {
        "extension": ".png",
        "signature": lambda content: content.startswith(
            b"\x89PNG\r\n\x1a\n"
        ),
    },
    "image/webp": {
        "extension": ".webp",
        "signature": lambda content: (
            len(content) >= 12
            and content[:4] == b"RIFF"
            and content[8:12] == b"WEBP"
        ),
    },
    "application/pdf": {
        "extension": ".pdf",
        "signature": lambda content: content.startswith(b"%PDF-"),
    },
}


# =========================================================
# ACCESS CONTROL
# =========================================================

def get_participant_contract(
    contract_id: int,
    current_user: User,
    db: Session,
) -> Contract:
    """
    Retrieve a contract only if the current user is
    its assigned Client or Freelancer.
    """

    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        (
            (Contract.client_id == current_user.id)
            | (Contract.freelancer_id == current_user.id)
        ),
    ).first()

    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found.",
        )

    return contract


# =========================================================
# FILE VALIDATION
# =========================================================

def validate_attachment(file: UploadFile) -> tuple[bytes, str, str]:
    """
    Validate attachment size, MIME type, and file signature.
    Returns file content, validated MIME type, and safe filename.
    """

    content_type = file.content_type or ""

    if content_type not in ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{content_type}' is not allowed.",
        )

    original_filename = file.filename or "attachment"

    safe_filename = Path(
        original_filename.replace("\\", "/")
    ).name.strip()

    if not safe_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid attachment filename.",
        )

    if len(safe_filename) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Attachment filename must not exceed 255 characters.",
        )

    content = file.file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty files cannot be uploaded.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Each attachment must not exceed 10 MB.",
        )

    file_type = ALLOWED_FILE_TYPES[content_type]

    if not file_type["signature"](content):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The file content does not match its declared file type.",
        )

    return content, content_type, safe_filename


# =========================================================
# GET CONTRACT THREAD
# =========================================================

@router.get(
    "/{contract_id}",
    response_model=ContractThreadResponse,
)
def get_contract_thread(
    contract_id: int,
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = get_participant_contract(
        contract_id,
        current_user,
        db,
    )

    thread = db.query(ContractThread).filter(
        ContractThread.contract_id == contract.id
    ).first()

    if thread is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig Ticket Thread not found.",
        )

    return thread


# =========================================================
# GET THREAD MESSAGES
# =========================================================

@router.get(
    "/{contract_id}/messages",
    response_model=list[ContractMessageResponse],
)
def get_thread_messages(
    contract_id: int,
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = get_participant_contract(
        contract_id,
        current_user,
        db,
    )

    thread = db.query(ContractThread).filter(
        ContractThread.contract_id == contract.id
    ).first()

    if thread is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig Ticket Thread not found.",
        )

    messages = db.query(ContractMessage).filter(
        ContractMessage.thread_id == thread.id
    ).order_by(
        ContractMessage.created_at.asc()
    ).all()

    if not messages:
        return []

    message_ids = [message.id for message in messages]

    attachments = db.query(
        ContractMessageAttachment
    ).filter(
        ContractMessageAttachment.message_id.in_(message_ids)
    ).order_by(
        ContractMessageAttachment.created_at.asc()
    ).all()

    attachments_by_message = {}

    for attachment in attachments:
        attachments_by_message.setdefault(
            attachment.message_id,
            [],
        ).append(
            ContractMessageAttachmentResponse.model_validate(
                attachment
            )
        )

    results = []

    for message in messages:
        results.append(
            ContractMessageResponse(
                id=message.id,
                thread_id=message.thread_id,
                sender_id=message.sender_id,
                message=message.message,
                external_url=message.external_url,
                created_at=message.created_at,
                attachments=attachments_by_message.get(
                    message.id,
                    [],
                ),
            )
        )

    return results


# =========================================================
# CREATE THREAD MESSAGE WITH ATTACHMENTS
# =========================================================

@router.post(
    "/{contract_id}/messages",
    response_model=ContractMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_thread_message(
    contract_id: int,
    message: str | None = Form(default=None),
    external_url: str | None = Form(default=None),
    files: list[UploadFile] | None = File(default=None),
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = get_participant_contract(
        contract_id,
        current_user,
        db,
    )

    if contract.status == "paid_out":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This contract has been completed. New messages are disabled.",
        )

    thread = db.query(ContractThread).filter(
        ContractThread.contract_id == contract.id
    ).first()

    if thread is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig Ticket Thread not found.",
        )

    uploaded_files = files or []

    if len(uploaded_files) > MAX_ATTACHMENTS_PER_MESSAGE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"You can upload a maximum of "
                f"{MAX_ATTACHMENTS_PER_MESSAGE} attachments per message."
            ),
        )

    try:
        message_data = ContractMessageCreate(
            message=message,
            external_url=external_url,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(include_input=False),
        )

    if (
        not message_data.message
        and not message_data.external_url
        and not uploaded_files
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A message, external URL, or attachment is required.",
        )

    validated_files = []
    total_attachment_size = 0

    for file in uploaded_files:
        content, content_type, filename = validate_attachment(file)

        total_attachment_size += len(content)

        if total_attachment_size > MAX_TOTAL_ATTACHMENT_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="The total size of all attachments must not exceed 20 MB.",
            )

        validated_files.append({
            "content": content,
            "content_type": content_type,
            "filename": filename,
        })

    uploaded_storage_paths = []
    database_committed = False

    try:
        new_message = ContractMessage(
            thread_id=thread.id,
            sender_id=current_user.id,
            message=message_data.message,
            external_url=message_data.external_url,
        )

        db.add(new_message)
        db.flush()

        # Determine the other contract participant.
        recipient_id = (
            contract.freelancer_id
            if current_user.id == contract.client_id
            else contract.client_id
        )

        # Notify the other participant about the new message.
        create_notification(
            db=db,
            user_id=recipient_id,
            title="New Gig Ticket Message",
            message=(
                f"{current_user.full_name} sent you a new message "
                f"in contract #{contract.id}."
            ),
            notification_type="contract_message",
            related_type="contract",
            related_id=contract.id,
        )

        for attachment in validated_files:
            file_type = ALLOWED_FILE_TYPES[
                attachment["content_type"]
            ]

            unique_filename = (
                f"{uuid.uuid4().hex}{file_type['extension']}"
            )

            storage_path = (
                f"{contract.id}/"
                f"{thread.id}/"
                f"{new_message.id}/"
                f"{unique_filename}"
            )

            upload_private_file(
                bucket=settings.supabase_contract_attachments_bucket,
                storage_path=storage_path,
                file_content=attachment["content"],
                content_type=attachment["content_type"],
            )

            # Track the remote file immediately after a successful upload.
            uploaded_storage_paths.append(storage_path)

            attachment_record = ContractMessageAttachment(
                message_id=new_message.id,
                file_name=attachment["filename"],
                storage_path=storage_path,
                mime_type=attachment["content_type"],
                file_size=len(attachment["content"]),
            )

            db.add(attachment_record)

        db.commit()
        database_committed = True

    except Exception:
        db.rollback()

        # Only remove remote files when the database transaction
        # did not commit successfully.
        if not database_committed:
            for storage_path in uploaded_storage_paths:
                try:
                    delete_file(
                        bucket=settings.supabase_contract_attachments_bucket,
                        storage_path=storage_path,
                    )
                except Exception:
                    logger.exception(
                        "Failed to clean up attachment: %s",
                        storage_path,
                    )

        logger.exception(
            "Failed to create Gig Ticket Thread message."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to send message or upload attachments.",
        )

    # The transaction has committed. Post-commit retrieval errors
    # must never trigger deletion of committed attachment files.
    try:
        db.refresh(new_message)

        saved_attachments = db.query(
            ContractMessageAttachment
        ).filter(
            ContractMessageAttachment.message_id == new_message.id
        ).order_by(
            ContractMessageAttachment.created_at.asc()
        ).all()

        response_data = ContractMessageResponse(
            id=new_message.id,
            thread_id=new_message.thread_id,
            sender_id=new_message.sender_id,
            message=new_message.message,
            external_url=new_message.external_url,
            created_at=new_message.created_at,
            attachments=[
                ContractMessageAttachmentResponse.model_validate(
                    attachment
                )
                for attachment in saved_attachments
            ],
        )

    except Exception:
        logger.exception(
            "Message was committed, but its response could not be loaded."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Message was saved, but its response could not be loaded. "
                "Refresh the thread before trying to send the message again."
            ),
        )

    return response_data


# =========================================================
# DOWNLOAD THREAD ATTACHMENT
# =========================================================

@router.get(
    "/{contract_id}/attachments/{attachment_id}/download",
)
def download_thread_attachment(
    contract_id: int,
    attachment_id: int,
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = get_participant_contract(
        contract_id,
        current_user,
        db,
    )

    attachment = db.query(
        ContractMessageAttachment
    ).join(
        ContractMessage,
        ContractMessage.id == ContractMessageAttachment.message_id,
    ).join(
        ContractThread,
        ContractThread.id == ContractMessage.thread_id,
    ).filter(
        ContractMessageAttachment.id == attachment_id,
        ContractThread.contract_id == contract.id,
    ).first()

    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found.",
        )

    try:
        signed_url = create_signed_url(
            bucket=settings.supabase_contract_attachments_bucket,
            storage_path=attachment.storage_path,
            expires_in=300,
        )

    except Exception:
        logger.exception(
            "Failed to generate signed attachment URL."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to access attachment.",
        )

    return {
        "download_url": signed_url,
        "expires_in": 300,
    }


# =========================================================
# EDIT THREAD MESSAGE
# =========================================================

@router.patch(
    "/{contract_id}/messages/{message_id}",
    response_model=ContractMessageResponse,
)
@limiter.limit("10/minute")
def edit_thread_message(
    contract_id: int,
    message_id: int,
    message_data: ContractMessageCreate,
    request: Request,
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = get_participant_contract(
        contract_id,
        current_user,
        db,
    )

    if contract.status == "paid_out":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Messages cannot be edited after contract completion.",
        )

    thread = db.query(ContractThread).filter(
        ContractThread.contract_id == contract.id
    ).first()

    if thread is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig Ticket Thread not found.",
        )

    message = db.query(ContractMessage).filter(
        ContractMessage.id == message_id,
        ContractMessage.thread_id == thread.id,
        ContractMessage.sender_id == current_user.id,
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found or you are not its sender.",
        )

    attachments = db.query(
        ContractMessageAttachment
    ).filter(
        ContractMessageAttachment.message_id == message.id
    ).order_by(
        ContractMessageAttachment.created_at.asc()
    ).all()

    if (
        not message_data.message
        and not message_data.external_url
        and not attachments
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A message must contain text, an external URL, or an attachment.",
        )

    try:
        message.message = message_data.message
        message.external_url = message_data.external_url

        db.commit()

    except Exception:
        db.rollback()

        logger.exception("Failed to edit thread message.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to edit message.",
        )

    # The edit is committed. A refresh failure must not be treated
    # as though the edit itself failed.
    try:
        db.refresh(message)
    except Exception:
        logger.exception(
            "Message was updated, but refreshing it failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Message was updated, but could not be reloaded. "
                "Refresh the thread to see the saved changes."
            ),
        )

    return ContractMessageResponse(
        id=message.id,
        thread_id=message.thread_id,
        sender_id=message.sender_id,
        message=message.message,
        external_url=message.external_url,
        created_at=message.created_at,
        attachments=[
            ContractMessageAttachmentResponse.model_validate(
                attachment
            )
            for attachment in attachments
        ],
    )


# =========================================================
# DELETE THREAD MESSAGE
# =========================================================

@router.delete(
    "/{contract_id}/messages/{message_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
@limiter.limit("10/minute")
def delete_thread_message(
    contract_id: int,
    message_id: int,
    request: Request,
    current_user: User = Depends(
        require_roles("client", "freelancer")
    ),
    db: Session = Depends(get_db),
):
    contract = get_participant_contract(
        contract_id,
        current_user,
        db,
    )

    if contract.status == "paid_out":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Messages cannot be deleted after contract completion.",
        )

    thread = db.query(ContractThread).filter(
        ContractThread.contract_id == contract.id
    ).first()

    if thread is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gig Ticket Thread not found.",
        )

    message = db.query(ContractMessage).filter(
        ContractMessage.id == message_id,
        ContractMessage.thread_id == thread.id,
        ContractMessage.sender_id == current_user.id,
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found or you are not its sender.",
        )

    attachments = db.query(
        ContractMessageAttachment
    ).filter(
        ContractMessageAttachment.message_id == message.id
    ).all()

    storage_paths = [
        attachment.storage_path
        for attachment in attachments
    ]

    try:
        for attachment in attachments:
            db.delete(attachment)

        db.flush()  # Delete attachment rows before deleting their parent message.
        db.delete(message)
        db.commit()

    except Exception:
        db.rollback()

        logger.exception("Failed to delete thread message.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete message.",
        )

    # Delete remote files only after the database transaction succeeds.
    for storage_path in storage_paths:
        try:
            delete_file(
                bucket=settings.supabase_contract_attachments_bucket,
                storage_path=storage_path,
            )

        except Exception:
            logger.exception(
                "Failed to delete Supabase attachment: %s",
                storage_path,
            )

    return Response(status_code=status.HTTP_204_NO_CONTENT)