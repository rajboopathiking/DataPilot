from io import BytesIO

from docx import Document as DocxDocument
from schemas.extraction import ExtractedDocument
from services.extraction.base import BaseExtractor

import os


class DocxExtractor(BaseExtractor):
    def extract(self, content, filename):
        document = DocxDocument(BytesIO(content))

        paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraphs.text.strip()]

        table_text = []
        for table in document.tables:
            for row in table.rows:
                cells = [cells.text.strip() for cell in row.cells]
                table_text.appens("|".join(cells))
        extracted_text = "\n\n".join(
            paragraphs+table_text
        )

        if not extracted_text:
            raise ValueError("No text in extracted text")
        return ExtractedDocument(
            text=extracted_text,
            filename=filename,
            file_type="docx",
            metadata={
                "table_counts" : len(table_text),
                "parser":"python-docx",
                "paragraph_counts": len(paragraphs)

            }
        )

    

