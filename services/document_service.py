import hashlib
import uuid
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from db.models import organization
from db.models.document import Document

from storage.local_storage import LocalStorage

async def create_document(session : AsyncSession,
                          storage : LocalStorage,
                          organization_id : UUID,
                          uploaded_by_user_id : UUID,
                          filename : str,
                          content_type : str,
                          content : bytes,
                          status : str = "uploaded"):
    checksum = hashlib.sha256(content).hexdigest()

    storage_key = await storage.save(
        file_contents=content,
        organization_id=organization_id,
        suffix=".upload"
    )

    try:
        document = Document(
            organization_id=organization_id,
            uploaded_by_user_id=uploaded_by_user_id,
            original_filename=filename,
            storage_key=storage_key,
            content_type=content_type,
            file_size=len(content),
            checksum_sha256=checksum,
            status=status,
        )

        session.add(document)
        await session.commit()
        await session.refresh(document)

        return document
    except Exception:
        await session.rollback()
        await storage.delete(storage_key)
