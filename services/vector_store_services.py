from services.retrieval.retrieval import vector_store
from services.chunking_service import process_document_text
from services.extraction_service import extract_document
from core.config import logger, get_config

from sqlalchemy import select

from typing import Optional

from langchain_core.documents import Document as LangChainDocument
from db import Document
from db.session import sessionLocal
from storage.local_storage import LocalStorage
from services.settings_service import require_gemini_api_key


settings = get_config()

async def add_documents_to_vectorstore(
        document_id,
        organization_id,
        content: bytes,
        filename: str,
):
    storage = LocalStorage(settings.storage_dir)

    async with sessionLocal() as session:
        document = await session.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.organization_id == organization_id,
            )
        )

        if document is None:
            logger.warning(f"Document {document_id} not found for indexing")
            return None

        if document.status == "indexed":
            logger.info(f"Document {document_id} already indexed, skipping")
            return None

        document.status = "processing"
        document.error_message = None
        await session.commit()

        try:
            api_key = await require_gemini_api_key(session, organization_id)

            extracted = await extract_document(
                content=content,
                filename=filename,
            )
            chunks = process_document_text(extracted.text)

            if not chunks:
                raise ValueError("Document processing produced no text chunks.")

            documents = [
                LangChainDocument(
                    page_content=chunk.text,
                    metadata={
                        "chunk_index": chunk.chunk_index,
                        "start_char": chunk.start_char,
                        "end_char": chunk.end_char,
                    },
                )
                for chunk in chunks
            ]

            res = await vector_store.add_documents(
                organization_id=organization_id,
                document_id=document_id,
                documents=documents,
                api_key=api_key,
            )

            if not res:
                raise RuntimeError("Vector store returned no indexed point ids.")

            document.status = "indexed"
            document.error_message = None
            await session.commit()

            try:
                await storage.delete(document.storage_key)
            except Exception:
                logger.exception(
                    f"Document {document_id} was indexed, but its stored file could not be deleted"
                )

            logger.info(
                f"Document {document_id} indexed with {len(documents)} chunks"
            )
            return res

        except Exception as exc:
            await session.rollback()

            document = await session.scalar(
                select(Document).where(Document.id == document_id)
            )

            if document is not None:
                document.status = "failed"
                document.error_message = str(exc)[:1000]
                await session.commit()

            logger.exception(
                f"Vector indexing failed for document {document_id}"
            )
            return None


async def delete_document_from_vectorstore(
        organization_id : str,
        document_id : str,
):
    return await vector_store.delete_document(
        organization_id=organization_id,
        document_id=document_id
    )

from core.llm import get_agent
from langchain_core.tools import tool

async def search_document(
        query: str,
        organization_id: str,
        document_id: Optional[str] = None,
        limit: int = 5,
        score_threshold: Optional[float] = None,
        api_key: Optional[str] = None,
):
    """Search the organization's indexed documents for relevant chunks.

    Args:
        query: Natural-language search query.
        organization_id: Tenant organization to search within.
        document_id: Optional document to restrict the search to.
        limit: Maximum number of matching chunks to return.
        score_threshold: Minimum similarity score for a chunk to be returned.
    """
    res = await vector_store.search(
        query=query,
        organization_id=organization_id,
        document_id=document_id,
        limit=limit,
        score_threshold=score_threshold,
        api_key=api_key,
    )

    if res:
        return res
    else:
        return None

def build_search_tool(
        organization_id: str,
        document_id: Optional[str] = None,
        api_key: Optional[str] = None,
):
    @tool
    async def search_organization_documents(
        query: str,
        limit: int = 5,
        score_threshold: Optional[float] = None,
    ):
        """Search this organization's indexed documents for passages relevant to the question.

        Args:
            query: Natural-language search query.
            limit: Maximum number of matching chunks to return.
            score_threshold: Minimum similarity score for a chunk to be returned.
        """
        try:
            results = await search_document(
                query=query,
                organization_id=organization_id,
                document_id=document_id,
                limit=limit,
                score_threshold=score_threshold,
                api_key=api_key,
            )
        except Exception as exc:
            logger.exception("Document search failed")
            return (
                "ERROR: The document index is temporarily unreachable "
                f"({type(exc).__name__}). Do not fabricate document content. "
                "Tell the user the search could not be completed and to retry shortly."
            )

        return results

    return search_organization_documents

async def query_(query : str,
                organization_id: str,
                id : str,
                        document_id: Optional[str] = None,
                        ):
    async with sessionLocal() as session:
        api_key = await require_gemini_api_key(session, organization_id)

    rag_agent = await get_agent(
        tools=[build_search_tool(organization_id, document_id, api_key)],
        api_key=api_key,
              )
    res = await rag_agent.ainvoke({"messages":[
        {"role":"user","content": query}
    ]},config={
        "configurable":{
            "thread_id": id
        }
    })

    structured = res.get("structured_response") if res else None

    if structured is not None:
        return structured.model_dump()

    return {}


    