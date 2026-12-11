from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from api.deps import current_user, database_session, require_roles
from db import User
from services.settings_service import (
    clear_organization_gemini_api_key,
    get_settings_status,
    resolve_gemini_api_key,
    set_organization_gemini_api_key,
)

router = APIRouter(
    prefix="/settings",
    tags=["settings"],
)

GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"

Manager = Annotated[User, Depends(require_roles("owner", "admin"))]


class UpdateSettingsRequest(BaseModel):
    gemini_api_key: str = Field(min_length=10, max_length=300)

    @field_validator("gemini_api_key")
    @classmethod
    def validate_api_key(cls, value: str) -> str:
        value = value.strip()
        if not value or any(char.isspace() for char in value):
            raise ValueError("API key must not contain whitespace.")
        return value


class TestKeyRequest(BaseModel):
    gemini_api_key: str | None = None


@router.get("")
async def read_settings(
    user: current_user,
    session: database_session,
):
    return await get_settings_status(session, user.organization_id)


@router.put("")
async def update_settings(
    request: UpdateSettingsRequest,
    user: Manager,
    session: database_session,
):
    await set_organization_gemini_api_key(
        session=session,
        organization_id=user.organization_id,
        api_key=request.gemini_api_key,
    )
    return await get_settings_status(session, user.organization_id)


@router.delete("")
async def delete_settings(
    user: Manager,
    session: database_session,
):
    await clear_organization_gemini_api_key(
        session=session,
        organization_id=user.organization_id,
    )
    return await get_settings_status(session, user.organization_id)


@router.post("/test")
async def test_settings(
    request: TestKeyRequest,
    user: current_user,
    session: database_session,
):
    api_key = (request.gemini_api_key or "").strip()
    if not api_key:
        api_key = await resolve_gemini_api_key(session, user.organization_id)

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No Gemini API key available to test.",
        )

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                GEMINI_MODELS_URL,
                params={"key": api_key},
            )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach Google's API to validate the key.",
        ) from None

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The Gemini API key was rejected by Google.",
        )

    return {"valid": True}
