import asyncio

from schemas.extraction import ExtractedDocument
from services.extraction.base import BaseExtractor
from services.extraction.factory import get_extractor

async def extract_document(content : bytes,
                           filename : str):
    extractor = get_extractor(
        filename=filename
    )

    return await asyncio.to_thread(
        extractor.extract,
        content,
        filename
    )