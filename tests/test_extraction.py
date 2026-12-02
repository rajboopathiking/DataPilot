
from io import BytesIO

import pytest
from docx import Document as DocxDocument
from openpyxl import Workbook

from services.extraction_service import extract_document


@pytest.mark.asyncio
async def test_extract_txt():
    result = await extract_document(
        b"DataPilot AI document extraction test.",
        "sample.txt",
    )

    assert result.file_type == "text"
    assert "DataPilot AI" in result.text


# @pytest.mark.asyncio
# async def test_extract_csv():
#     content = b"name,department\nAlice,Engineering\nBob,Finance"

#     result = await extract_document(content, "employees.csv")

#     assert result.file_type == "csv"
#     assert "Alice" in result.text
#     assert "Engineering" in result.text


# @pytest.mark.asyncio
# async def test_extract_docx():
#     document = DocxDocument()
#     document.add_paragraph("DataPilot AI DOCX test")

#     buffer = BytesIO()
#     document.save(buffer)

#     result = await extract_document(
#         buffer.getvalue(),
#         "sample.docx",
#     )

#     assert result.file_type == "docx"
#     assert "DataPilot AI DOCX test" in result.text


# @pytest.mark.asyncio
# async def test_extract_xlsx():
#     workbook = Workbook()
#     worksheet = workbook.active
#     worksheet.title = "Employees"

#     worksheet.append(["Name", "Department"])
#     worksheet.append(["Alice", "Engineering"])

#     buffer = BytesIO()
#     workbook.save(buffer)

#     result = await extract_document(
#         buffer.getvalue(),
#         "employees.xlsx",
#     )

#     assert result.file_type == "xlsx"
#     assert "Alice" in result.text
#     assert "Engineering" in result.text


# @pytest.mark.asyncio
# async def test_unsupported_file():
#     with pytest.raises(ValueError, match="Unsupported"):
#         await extract_document(
#             b"some content",
#             "sample.exe",
#         )


# @pytest.mark.asyncio
# async def test_empty_txt():
#     with pytest.raises(ValueError, match="empty"):
#         await extract_document(
#             b"   ",
#             "empty.txt",
#         )
