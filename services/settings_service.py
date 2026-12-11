from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_config, logger
from core.crypto import decrypt_secret, encrypt_secret
from db.models.organization_settings import OrganizationSettings


class MissingAPIKeyError(RuntimeError):
    """Raised when no Gemini API key is available for an organization."""


def mask_api_key(api_key: str | None) -> str | None:
    if not api_key:
        return None
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}...{api_key[-4:]}"


async def get_stored_gemini_api_key(
    session: AsyncSession,
    organization_id: UUID,
) -> str | None:
    row = await session.get(OrganizationSettings, organization_id)
    if row is None or not row.gemini_api_key:
        return None

    api_key = decrypt_secret(row.gemini_api_key)
    if api_key is None:
        logger.error(
            "Stored Gemini API key could not be decrypted",
            organization_id=str(organization_id),
        )
    return api_key


async def resolve_gemini_api_key(
    session: AsyncSession,
    organization_id: UUID,
) -> str | None:
    stored = await get_stored_gemini_api_key(session, organization_id)
    if stored:
        return stored
    return get_config().gemini_api_key or None


async def require_gemini_api_key(
    session: AsyncSession,
    organization_id: UUID,
) -> str:
    api_key = await resolve_gemini_api_key(session, organization_id)
    if not api_key:
        raise MissingAPIKeyError(
            "No Gemini API key configured. Add one in Settings, "
            "or set GEMINI_API_KEY on the server."
        )
    return api_key


async def set_organization_gemini_api_key(
    session: AsyncSession,
    organization_id: UUID,
    api_key: str,
) -> OrganizationSettings:
    row = await session.get(OrganizationSettings, organization_id)
    if row is None:
        row = OrganizationSettings(organization_id=organization_id)
        session.add(row)

    row.gemini_api_key = encrypt_secret(api_key)
    await session.commit()
    await session.refresh(row)
    return row


async def clear_organization_gemini_api_key(
    session: AsyncSession,
    organization_id: UUID,
) -> bool:
    row = await session.get(OrganizationSettings, organization_id)
    if row is None or not row.gemini_api_key:
        return False

    row.gemini_api_key = None
    await session.commit()
    return True


async def get_settings_status(
    session: AsyncSession,
    organization_id: UUID,
) -> dict:
    stored = await get_stored_gemini_api_key(session, organization_id)
    deployment_key = bool(get_config().gemini_api_key)

    if stored:
        source = "organization"
    elif deployment_key:
        source = "deployment"
    else:
        source = "none"

    return {
        "has_personal_key": stored is not None,
        "gemini_api_key_preview": mask_api_key(stored),
        "deployment_key_available": deployment_key,
        "active_key_source": source,
    }
