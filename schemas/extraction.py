from email.policy import default

from pydantic import BaseModel,Field

class ExtractedDocument(BaseModel):
    text : str
    filename : str
    file_type : str
    page_count : int | None = None
    metadata : dict = Field(default_factory=dict)