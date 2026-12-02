from datetime import datetime
from uuid import UUID
from typing import Literal,Optional,Any

from pydantic import BaseModel,Field,ConfigDict
from pytest import Config

DocumentStatus = Literal[
    "uploaded",
    "queued",
    "processing",
    "indexed",
    "failed"
]

class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id : UUID
    organization_id : UUID
    uploaded_by_user_id : UUID
    original_filename : str
    content_type :str
    file_size : int
    checksum_sha256: str
    status : DocumentStatus
    error_message : str | None
    created_at : datetime

