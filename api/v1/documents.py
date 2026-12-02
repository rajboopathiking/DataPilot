from pathlib import Path
from typing import Annotated

from fastapi import APIRouter,File,UploadFile,HTTPException,status
from api.deps import current_user,database_session
from db.models.document import Document
from schemas.document import DocumentResponse, DocumentStatus
from services.document_service import create_document
from storage.local_storage import LocalStorage
from workers.document_tasks import process_document


from core import get_config


router = APIRouter(
    prefix="/documents",
    tags=["documents"]
)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".xlsx",
}

MIME_TYPES = {
    ".pdf": {"application/pdf"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    },
    ".txt": {"text/plain"},
    ".csv": {"text/csv", "application/vnd.ms-excel"},
    ".xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    },
}

@router.post("/upload",
             response_model=DocumentResponse,
             status_code=status.HTTP_201_CREATED)
async def upload(current_user : current_user,
                 session : database_session,
                 file : Annotated[
        UploadFile,
        File(description="Upload PDF, DOCX, TXT, CSV or XLSX")
    ]):
    settings = get_config()
    print("UPLOAD FUNCTION EXECUTED")
    print("Filename:", file.filename)
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()

    if not filename or suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported document format.",
        )

    content_type = file.content_type or ""

    if content_type not in MIME_TYPES[suffix]:
        raise HTTPException(
            status_code=415,
            detail="File content type does not match the allowed format.",
        )
    max_size = settings.file_upload_size* 1024*1024

    content = await file.read(max_size+1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"Maximum upload size is {max_size} MB.",
        )

    storage = LocalStorage(settings.storage_dir)

    document = await create_document(
        session=session,
        storage=storage,
        organization_id=current_user.organization_id,
        uploaded_by_user_id=current_user.id,
        filename=filename,
        content_type=content_type,
        content=content,
    )

    try:
        document.status = "queued"
        await session.commit()
        await session.refresh(document)

        process_document.delay(str(document.id))

    except Exception as exc:
        await session.rollback()

        # The document was saved already. Mark it failed if dispatch fails.
        saved_document = await session.get(Document, document.id)

        if saved_document is not None:
            saved_document.status = "failed"
            saved_document.error_message = (
                "Unable to submit document for background processing."
            )
            await session.commit()

        raise HTTPException(
            status_code=503,
            detail="Document was saved, but background processing could not be started.",
        ) from exc

    return document


from sqlalchemy import select

@router.get(
    "/",
    response_model=list[DocumentResponse],
)
async def list_documents(
    current_user: current_user,
    session: database_session,
):
    result = await session.scalars(
        select(Document)
        .where(
            Document.organization_id == current_user.organization_id
        )
        .order_by(Document.created_at.desc())
        .limit(100)
    )

    return result.all()