from io import BytesIO
from pydataui import page
from pypdf import PdfReader

from schemas.extraction import ExtractedDocument
from services.extraction.base import BaseExtractor

class PDFExtractor(BaseExtractor):
    def extract(self,content : bytes, filename : str) -> ExtractedDocument:
        reader = PdfReader(BytesIO(content))

        if reader.is_encrypted:
            raise ValueError("File is encrypted")

        pages = []

        for pageno,page in enumerate(reader.pages,start=1):
            pages_text = page.extract_text() or ""

            pages.append(
                f"[Page No {pageno}] \n {pages_text}"
            )

        extracted_text = '\n\n'.join(pages)
        if not extracted_text.strip():
            raise ValueError("No text content from Extracted Pdf, may be images there ")

        return ExtractedDocument(
            text = extracted_text,
            filename=filename,
            file_type="pdf",
            pages_count = len(reader.pages),
            metadata={
                "parser":"pypdf"
            }
        )


