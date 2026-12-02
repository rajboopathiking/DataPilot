import csv
from io import StringIO

from services.extraction.base import BaseExtractor
from schemas.extraction import ExtractedDocument

class CSVExtractor(BaseExtractor):
    def extract(self, content, filename):
        try:
            decoder = content.decode("utf-8-sig")
        except UnicodeDecodeError as err:
            raise ValueError("Error in Decoding") from err

        reader = csv(StringIO(decoder))

        rows = [' | '.join(cell.strip() for cell in row) for row in rows]

        extracted_text = "\n".join(rows)

        if not extracted_text.strip():
            raise ValueError("CSV file is empty.")

        return ExtractedDocument(
            text=extracted_text,
            filename=filename,
            file_type="csv",
            metadata={
                "parser": "csv",
                "row_count": len(rows),
            },
        )