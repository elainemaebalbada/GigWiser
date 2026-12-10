from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ContractThreadResponse(BaseModel):
    id: int
    contract_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)