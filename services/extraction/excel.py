
from io import BytesIO

from openpyxl import load_workbook

from schemas.extraction import ExtractedDocument
from services.extraction.base import BaseExtractor


class ExcelExtractor(BaseExtractor):

    def extract(
        self,
        content: bytes,
        filename: str,
    ) -> ExtractedDocument:

        workbook = load_workbook(
            BytesIO(content),
            read_only=True,
            data_only=True,
        )

        sheets = []

        try:
            for worksheet in workbook.worksheets:
                sheets.append(f"[Sheet: {worksheet.title}]")

                for row in worksheet.iter_rows(values_only=True):
                    values = [
                        str(value) if value is not None else ""
                        for value in row
                    ]

                    if any(value.strip() for value in values):
                        sheets.append(" | ".join(values))

        finally:
            workbook.close()

        extracted_text = "\n".join(sheets)

        if not extracted_text.strip():
            raise ValueError("No data found in Excel workbook.")

        return ExtractedDocument(
            text=extracted_text,
            filename=filename,
            file_type="xlsx",
            metadata={
                "parser": "openpyxl",
            },
        )
