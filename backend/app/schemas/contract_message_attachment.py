
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ContractMessageAttachmentResponse(BaseModel):
    id: int
    message_id: int
    file_name: str
    mime_type: str
    file_size: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
