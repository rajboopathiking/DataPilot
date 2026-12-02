from importlib import readers

from services.extraction.base import BaseExtractor
from schemas.extraction import ExtractedDocument

class TextExtractor(BaseExtractor):
    def extract(self, content, filename) -> ExtractedDocument:
        try:
            extracted_text = content.decode("utf-8-sig")
        except UnicodeDecodeError as err:
            raise ValueError("file not correct") from err

        return ExtractedDocument(
            text=extracted_text,
            filename=filename,
            file_type="text",
            metadata = {
                "parser":"no default unicode decode (utf-8)",
            }
        )
