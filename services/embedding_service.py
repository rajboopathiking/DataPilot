import asyncio
from core.config import get_config

import httpx
import structlog

logger = structlog.get_logger(__name__)


embedding_url = "https://ensemble-kyle-theaters-romantic.trycloudflare.com/"

logger.info(f"calling {embedding_url} ...")

class EmbeddingService:
    def __init__(self):
        setting = get_config()

    async def embed_text(self, text: str) -> list[float]:
        return await asyncio.to_thread(
            self._encode,
            text,
        )

    async def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        async with httpx.AsyncClient() as client:
            result = client.post(url=embedding_url,json={
                "text":texts
            })
            logger.info("embed texts working fine ...")
        return result.tolist()

    async def _encode(self, text: str) -> list[float]:
        async with httpx.AsyncClient() as client:
            result = client.post(url=embedding_url,json={
                        "text":text
                    })
            
        return result.tolist()

    async def _encode_batch(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        async with httpx.AsyncClient() as client:
                    result = client.post(url=embedding_url,json={
                                "text":texts
                            })
        return result.tolist()