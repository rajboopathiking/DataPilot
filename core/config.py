from pydantic_settings import BaseSettings,SettingsConfigDict
import os

from dotenv import load_dotenv
from functools import lru_cache

from pydantic import Field
from pathlib import Path

from typing import List,Dict,Any
import structlog

logger = structlog.getLogger(__file__)

load_dotenv(".env")


class Config(BaseSettings):
    app_name : str = os.getenv("APP_NAME")
    app_env : str = os.getenv("APP_ENV","production")
    database_url : str = os.getenv("Database_URL")
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False
    )
    debug : bool = False
    jwt_secret_key : str = os.getenv("JWT_SECRET_KEY")
    secrets_encryption_key : str = os.getenv("SECRETS_ENCRYPTION_KEY", "")
    jwt_algorithm : str = "HS256"
    access_token_expiry_minutes : int = 30
    jwt_issuer : str = "data-pilot-issuer"
    jwt_author : str ="data-pilot-author"
    jwt_audience : str = "data-pilot-audience"
    redis_url : str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    file_upload_size : int = Field(
        gt=0,
        le=20,
        default=20
    )
    storage_dir : Path = Path("storage/documents")
    qdrant_api_key : str = os.getenv("QDRANT_APIKEY")
    qdrant_url : str = os.getenv("QDRANT_URL")
    qdrant_collection : str = "datapilot-ai"
    embedding_dim :int = 3072
    log_level : str = "INFO"
    gemini_api_key : str = os.getenv("GEMINI_API_KEY", "")

@lru_cache
def get_config():
    return Config()