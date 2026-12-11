
import asyncio
import random
from typing import Awaitable, Callable, Optional, TypeVar
from uuid import uuid4

from qdrant_client import QdrantClient, AsyncQdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document

from services.embedding_service import EmbeddingService
from core.config import get_config, logger
from services.retrieval.dns_fallback import install_dns_fallback, invalidate_dns_cache


settings = get_config()

COLLECTION_NAME = settings.qdrant_collection

install_dns_fallback()

QDRANT_RETRY_ATTEMPTS = 4
QDRANT_RETRY_INITIAL_DELAY = 1.0
QDRANT_RETRY_MAX_DELAY = 10.0

T = TypeVar("T")


# Sync client required by LangChain QdrantVectorStore
sync_client = QdrantClient(
    url=settings.qdrant_url,
    api_key=settings.qdrant_api_key,
    timeout=30,
    check_compatibility=False,
)

# Async client for actual async operations
async_client = AsyncQdrantClient(
    url=settings.qdrant_url,
    api_key=settings.qdrant_api_key,
    prefer_grpc=False,
    timeout=30,
    check_compatibility=False,
)

embedding_service = (
    EmbeddingService() if settings.gemini_api_key else None
)


async def with_qdrant_retry(
    operation: Callable[[], Awaitable[T]],
    attempts: int = QDRANT_RETRY_ATTEMPTS,
) -> T:
    """Retry transient Qdrant transport failures (DNS, timeouts, disconnects)."""
    delay = QDRANT_RETRY_INITIAL_DELAY

    for attempt in range(1, attempts + 1):
        try:
            return await operation()
        except (ResponseHandlingException, OSError, asyncio.TimeoutError) as exc:
            invalidate_dns_cache()
            if attempt == attempts:
                raise
            wait = min(delay, QDRANT_RETRY_MAX_DELAY)
            wait *= random.uniform(0.8, 1.2)
            logger.warning(
                "Qdrant request failed, retrying",
                attempt=attempt,
                max_attempts=attempts,
                retry_in_seconds=round(wait, 1),
                error=str(exc),
            )
            await asyncio.sleep(wait)
            delay *= 2


class VectorStore:

    def __init__(self):
        self.client = sync_client
        self.async_client = async_client
        self.embeddings = (
            embedding_service.embedding if embedding_service else None
        )
        self._stores: dict[str, QdrantVectorStore] = {}

        # langchain-qdrant 1.x QdrantVectorStore is sync-only: it performs
        # synchronous collection validation in __init__, so it must receive
        # the sync QdrantClient. Async calls (aadd_documents,
        # asimilarity_search_with_score) still work because LangChain runs
        # the sync implementation in a thread-pool executor.
        self.vector_store: QdrantVectorStore | None = None

    def _get_store(
        self,
        api_key: Optional[str] = None,
    ) -> QdrantVectorStore:
        """Return a vector store bound to the given API key's embeddings."""
        cache_key = api_key or ""
        store = self._stores.get(cache_key)

        if store is not None:
            return store

        if api_key:
            embeddings = EmbeddingService(api_key=api_key).embedding
        elif self.embeddings is not None:
            embeddings = self.embeddings
        else:
            raise ValueError(
                "No Gemini API key configured. Add one in Settings, "
                "or set GEMINI_API_KEY on the server."
            )

        store = QdrantVectorStore(
            client=self.client,
            collection_name=COLLECTION_NAME,
            embedding=embeddings,
            distance=models.Distance.COSINE,
            validate_collection_config=False,
        )

        if len(self._stores) >= 32:
            for key in list(self._stores):
                if key:
                    self._stores.pop(key)
                    break

        self._stores[cache_key] = store
        self.vector_store = self._stores.get("")
        return store

    # ----------------------------------
    # 1. Initialize Collection
    # ----------------------------------

    async def initialize_collection(self):

        exists = await with_qdrant_retry(
            lambda: self.async_client.collection_exists(
                collection_name=COLLECTION_NAME
            )
        )

        if exists:
            logger.info("Qdrant collection already exists")
            return

        vector_size = settings.embedding_dim

        await with_qdrant_retry(
            lambda: self.async_client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )
        )

        # Index frequently filtered metadata fields
        for field in ["metadata.organization_id", "metadata.document_id"]:
            await with_qdrant_retry(
                lambda field=field: self.async_client.create_payload_index(
                    collection_name=COLLECTION_NAME,
                    field_name=field,
                    field_schema=models.PayloadSchemaType.KEYWORD,
                )
            )

        logger.info("Qdrant collection initialized")

    # ----------------------------------
    # 2. Build Tenant Filter
    # ----------------------------------

    @staticmethod
    def build_filter(
        organization_id: str,
        document_id: Optional[str] = None,
    ):

        conditions = [
            models.FieldCondition(
                key="metadata.organization_id",
                match=models.MatchValue(value=organization_id),
            )
        ]

        if document_id:
            conditions.append(
                models.FieldCondition(
                    key="metadata.document_id",
                    match=models.MatchValue(value=document_id),
                )
            )

        return models.Filter(must=conditions)

    # ----------------------------------
    # 3. Upload Documents
    # ----------------------------------

    async def add_documents(
        self,
        organization_id: str,
        document_id: str,
        documents: list[Document],
        api_key: Optional[str] = None,
    ):

        if not documents:
            raise ValueError("No documents available for upload")

        prepared_documents = []

        for index, chunk in enumerate(documents, start=1):

            metadata = {
                **chunk.metadata,
                "organization_id": str(organization_id),
                "document_id": str(document_id),
                "chunk_index": index,
            }

            prepared_documents.append(
                Document(
                    page_content=chunk.page_content,
                    metadata=metadata,
                )
            )

        # Generate unique Qdrant point IDs
        point_ids = [str(uuid4()) for _ in prepared_documents]
        store = self._get_store(api_key)

        uploaded_ids = await with_qdrant_retry(
            lambda: store.aadd_documents(
                documents=prepared_documents,
                ids=point_ids,
            ),
            attempts=8,
        )

        

        logger.info(
            f"Uploaded {len(uploaded_ids)} chunks "
            f"for document {document_id}"
        )

        return uploaded_ids

    # ----------------------------------
    # 4. Delete Document
    # ----------------------------------

    async def delete_document(
        self,
        organization_id: str,
        document_id: str,
    ):

        query_filter = self.build_filter(
            organization_id=organization_id,
            document_id=document_id,
        )

        result = await with_qdrant_retry(
            lambda: self.async_client.delete(
                collection_name=COLLECTION_NAME,
                points_selector=models.FilterSelector(
                    filter=query_filter
                ),
                wait=True,
            )
        )

        logger.info(
            f"Deleted document {document_id} "
            f"from organization {organization_id}"
        )

        return result

    # ----------------------------------
    # 5. Semantic Search
    # ----------------------------------

    async def search(
        self,
        query: str,
        organization_id: str,
        document_id: Optional[str] = None,
        limit: int = 5,
        score_threshold: Optional[float] = None,
        api_key: Optional[str] = None,
    ):

        if not query.strip():
            raise ValueError("Search query cannot be empty")

        if limit < 1:
            raise ValueError("Limit must be greater than zero")

        query_filter = self.build_filter(
            organization_id=organization_id,
            document_id=document_id,
        )
        store = self._get_store(api_key)

        results = await with_qdrant_retry(
            lambda: store.asimilarity_search_with_score(
                query=query,
                k=limit,
                filter=query_filter,
            )
        )

        if score_threshold is not None:
            results = [
                (doc, score)
                for doc, score in results
                if score >= score_threshold
            ]

        return [
            {
                "content": doc.page_content,
                "metadata": doc.metadata,
                "score": score,
            }
            for doc, score in results
        ]

    # ----------------------------------
    # 6. Close Connections
    # ----------------------------------

    async def close(self):
        await self.async_client.close()
        self.client.close()


vector_store = VectorStore()
