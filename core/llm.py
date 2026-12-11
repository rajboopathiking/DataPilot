from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_agent

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from core.config import get_config


settings = get_config()

_default_llm: ChatGoogleGenerativeAI | None = None


@lru_cache(maxsize=32)
def _build_llm(api_key: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        api_key=api_key,
    )


def get_llm(api_key: str | None = None) -> ChatGoogleGenerativeAI:
    global _default_llm

    if api_key:
        return _build_llm(api_key)

    if not settings.gemini_api_key:
        raise ValueError(
            "No Gemini API key configured. Add one in Settings, "
            "or set GEMINI_API_KEY on the server."
        )

    if _default_llm is None:
        _default_llm = _build_llm(settings.gemini_api_key)

    return _default_llm

_saver = None
_saver_context = None


async def get_checkpointer() -> AsyncPostgresSaver:
    global _saver, _saver_context
    if _saver is None:
        _saver_context = AsyncPostgresSaver.from_conn_string(settings.database_url)
        _saver = await _saver_context.__aenter__()
        await _saver.setup()
    return _saver


async def close_checkpointer() -> None:
    global _saver, _saver_context
    if _saver_context is not None:
        await _saver_context.__aexit__(None, None, None)
        _saver_context = None
        _saver = None

from typing import Optional

from pydantic import BaseModel

class Response(BaseModel):
    answer : str
    citation : list[str]

system_prompt = """
Use RAG Tool and Return Correct if there is no means give i dont know , i dont have context
1) citation with answer
2) apply top k and score_threshold based on query condition
"""



async def get_agent(
        tools : list,
        system_prompt : str = system_prompt,
        api_key : Optional[str] = None,
):
    return create_agent(
        model=get_llm(api_key),
        tools=tools or [],
        system_prompt=system_prompt,
        checkpointer=await get_checkpointer(),
        response_format=Response,
    )
