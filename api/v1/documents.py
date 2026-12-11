from pathlib import Path
from typing import Annotated

from fastapi import APIRouter,File,UploadFile,HTTPException,status,Request, Response
from api.deps import current_user,database_session
from db.models.document import Document
from schemas.document import DocumentResponse, DocumentStatus
from services.document_service import create_document
from storage.local_storage import LocalStorage
from workers.document_tasks import process_document
from services.settings_service import MissingAPIKeyError, require_gemini_api_key
from core.rate_limiter import limiter

from fastapi import BackgroundTasks
from services.vector_store_services import (
    add_documents_to_vectorstore,
    delete_document_from_vectorstore,
    query_,
)
from pydantic import BaseModel
from uuid import UUID

from core import get_config
from core.config import logger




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
@limiter.limit("3/month")
async def upload(
     request: Request,
        response: Response,
        current_user : current_user,
                 session : database_session,
                 file : Annotated[
        UploadFile,
        File(description="Upload PDF, DOCX, TXT, CSV or XLSX"),
        
    ],
    bg_tasks: BackgroundTasks,
   
):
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

    try:
        await require_gemini_api_key(session, current_user.organization_id)
    except MissingAPIKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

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

    bg_tasks.add_task(
        add_documents_to_vectorstore,
        document.id,
        current_user.organization_id,
        content,
        filename,
    )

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


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_document(
    document_id: UUID,
    current_user: current_user,
    session: database_session,
    background_tasks: BackgroundTasks,
):
    document = await session.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == current_user.organization_id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    organization_id = str(current_user.organization_id)
    storage_key = document.storage_key

    try:
        await session.delete(document)
        await session.commit()
    except Exception:
        await session.rollback()
        raise

    background_tasks.add_task(
        delete_document_assets,
        organization_id=organization_id,
        document_id=str(document_id),
        storage_key=storage_key,
    )


async def delete_document_assets(
    organization_id: str,
    document_id: str,
    storage_key: str,
) -> None:
    """Remove vectors and the stored file after the API response is sent."""
    try:
        await delete_document_from_vectorstore(
            organization_id=organization_id,
            document_id=document_id,
        )
    except Exception:
        logger.exception(
            "Failed to delete vectors for document",
            organization_id=organization_id,
            document_id=document_id,
        )

    try:
        storage = LocalStorage(get_config().storage_dir)
        await storage.delete(storage_key)
    except Exception:
        logger.exception(
            "Failed to delete stored file for document",
            document_id=document_id,
            storage_key=storage_key,
        )


from services.vector_store_services import query_
from pydantic import BaseModel

class QueryRequest(BaseModel):
    id : str
    query : str
    organization_id : str | None = None

@router.post("/query")
async def query(req : QueryRequest, current_user: current_user, request : Request, response : Response):
    try:
        res = await query_(
            query=req.query,
            id=req.id,
            organization_id=str(current_user.organization_id)
        )
    except MissingAPIKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if res:
        return {
            "status": "success",
            **res,
        }
    return {"status": "success", "answer": "", "citation": []}