import asyncio
from core.config import get_config
from langchain_google_genai import GoogleGenerativeAIEmbeddings

import httpx
import structlog

logger = structlog.get_logger(__name__)

class EmbeddingService:
    def __init__(self, api_key: str | None = None):
        setting = get_config()
        self.api_key = api_key or setting.gemini_api_key
        self.embedding = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001",
        api_key=self.api_key
    )

        logger.info("Embedding Model Loaded")

    async def embed_text(self, text: str) -> list[float]:
        return await asyncio.to_thread(
            self._encode,
            text,
        )

    async def embed_texts(
        self,
        texts: list,
    ) -> list[list[float]]:

        results = await self.embedding.aembed_documents(
             texts
        )
        
        logger.info("embed texts working fine ...")
        if results:
            return results
        return None

    async def _encode(self, text: str) -> list[float]:
        result = await self.embedding.aembed_query(text)
        if result:
             return result
        return None

    async def _encode_batch(
        self,
        texts: list,
    ) -> list[list[float]]:
        result = await self.embedding.aembed_documents(texts)
        if result:
            return result
        return None