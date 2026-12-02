from sqlalchemy import select,text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from core import (get_config,Config,
                  hash_password,verify_password,
                  create_access_token)
from db import Organization,User
import uuid
import structlog

logger = structlog.get_logger(__name__)


class AuthenticationError(Exception):
    pass

class RegistrationConflictError(Exception):
    pass

async def register_organization_owner(
    session: AsyncSession,
    organization_name: str,
    organization_slug: str,
    full_name: str,
    email: str,
    password: str,
) -> User:
    normalized_email = email.strip().lower()
    normalized_slug = organization_slug.strip().lower()

    # Argon2 hashing is CPU-intensive; don't block the async event loop.
    hashed_password = await run_in_threadpool(hash_password, password)

    try:
        async with session.begin():
            organization = Organization(
                name=organization_name.strip(),
                slug=normalized_slug,
                is_active=True,
            )

            session.add(organization)
            await session.flush()

            user = User(
                organization_id=organization.id,
                full_name=full_name.strip(),
                email=normalized_email,
                password_hash=hashed_password,
                role="owner",
                is_active=True,
            )

            session.add(user)
            await session.flush()

    except IntegrityError as exc:
        logger.exception(
        "Registration database integrity error: %s",
        exc.orig,
    )
        raise RegistrationConflictError(
            "Organization slug or account already exists."
        ) from exc

    await session.refresh(user)
    return user

async def authenticate_user(
    session: AsyncSession,
    organization_slug: str,
    password: str,
    email: str,
):
    normalized_slug = organization_slug.strip().lower()
    normalized_email = email.strip().lower()

    statement = (
        select(User)
        .join(Organization, User.organization_id == Organization.id)
        .where(
            Organization.slug == normalized_slug,
            User.email == normalized_email,
            User.is_active.is_(True),
            Organization.is_active.is_(True),
        )
    )

    result = await session.execute(statement)
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("Invalid credentials.")

    password_valid = await run_in_threadpool(
        verify_password, password, user.password_hash
    )
    if not password_valid:
        raise AuthenticationError("Invalid credentials.")

    return user


def issue_access_token(user:User):
     return create_access_token(
           user_id=user.id,
        organization_id=user.organization_id,
     )
