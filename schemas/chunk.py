from re import I

from pydantic import BaseModel,Field

class DocumentChunk(BaseModel):
    chunk_index : int = Field(ge=0)
    text : str
    start_char : int
    end_char : int
    char_count : int