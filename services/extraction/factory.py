from services.extraction import (
    CSVExtractor,
    ExcelExtractor,
    TextExtractor,
    PDFExtractor,
    BaseExtractor,
    DocxExtractor
)

from schemas.extraction import ExtractedDocument

from pathlib import Path

EXTRACTORS : dict[str,BaseExtractor] = {
    ".pdf": PDFExtractor(),
    ".docx": DocxExtractor(),
    ".txt": TextExtractor(),
    ".csv": CSVExtractor(),
    ".xlsx": ExcelExtractor(),
}

def get_extractor(filename: str) -> BaseExtractor:

    extension = Path(filename).suffix.lower()

    extractor = EXTRACTORS.get(extension)

    if extractor is None:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    return extractor