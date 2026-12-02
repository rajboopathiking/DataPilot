
from schemas.chunk import DocumentChunk
from services.chunking.cleaner import clean_text
from services.chunking.chunker import chunk_text


def process_document_text(
    extracted_text: str,
    chunk_size: int = 1200,
    chunk_overlap: int = 200,
) -> list[DocumentChunk]:
    """
    Clean extracted document text and split it into chunks.
    """
    cleaned_text = clean_text(extracted_text)

    if not cleaned_text:
        return []

    return chunk_text(
        text=cleaned_text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
