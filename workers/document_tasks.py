
import asyncio
from pathlib import Path
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.config import get_config
from db.models.document import Document
from db.models.document_chunk import DocumentChunk
from services.chunking_service import process_document_text
from services.extraction_service import extract_document
from storage.local_storage import LocalStorage

import structlog

logger = structlog.getLogger(__name__)


async def _process_document(document_id: UUID) -> None:
    settings = get_config()
    storage = LocalStorage(settings.storage_dir)
    task_engine = create_async_engine(url=settings.database_url, pool_pre_ping=True)
    task_session_maker = async_sessionmaker(
        bind=task_engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )

    try:
        async with task_session_maker() as session:
            document = await session.scalar(
                select(Document).where(Document.id == document_id)
            )

            if document is None:
                logger.warning("Document %s was not found.", document_id)
                return

            if document.status == "indexed":
                return

            document.status = "processing"
            document.error_message = None
            await session.commit()

            try:
                file_path = await storage.get_path(document.storage_key)

                if not file_path.is_file():
                    raise FileNotFoundError(
                        "The original document file is missing."
                    )

                content = await asyncio.to_thread(file_path.read_bytes)

                extracted = await extract_document(
                    content=content,
                    filename=document.original_filename,
                )

                chunks = process_document_text(extracted.text)

                if not chunks:
                    raise ValueError(
                        "Document processing produced no text chunks."
                    )

                # Make processing idempotent: replace any previous chunks.
                await session.execute(
                    delete(DocumentChunk).where(
                        DocumentChunk.document_id == document.id
                    )
                )

                for chunk in chunks:
                    session.add(
                        DocumentChunk(
                            document_id=document.id,
                            organization_id=document.organization_id,
                            chunk_index=chunk.chunk_index,
                            text=chunk.text,
                            start_char=chunk.start_char,
                            end_char=chunk.end_char,
                            char_count=chunk.char_count,
                        )
                    )

                document.status = "indexed"
                document.error_message = None

                await session.commit()

                logger.info(
                    "Document %s processed successfully: %s chunks.",
                    document_id,
                    len(chunks),
                )

            except Exception as exc:
                await session.rollback()

                # Reload the record after rollback before updating its status.
                document = await session.scalar(
                    select(Document).where(Document.id == document_id)
                )

                if document is not None:
                    if document.status == "indexed":
                        logger.info(
                            "Document %s was already indexed; ignoring worker failure.",
                            document_id,
                        )
                        return

                    document.status = "failed"

                    # Keep the error concise; don't store extracted document text.
                    document.error_message = str(exc)[:1000]

                    await session.commit()

                logger.exception(
                    "Document processing failed for %s.",
                    document_id,
                )

                raise
    finally:
        await task_engine.dispose()


from workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="workers.document_tasks.process_document",
    max_retries=3,
    default_retry_delay=30,
)
def process_document(self, document_id: str) -> None:
    try:
        asyncio.run(_process_document(UUID(document_id)))
    except Exception as exc:
        raise self.retry(exc=exc) from exc



