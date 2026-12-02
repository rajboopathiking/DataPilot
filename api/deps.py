from sqlalchemy import select
from uuid import uuid4,UUID
import jwt
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from core import get_config
from db import Organization,User

from sqlalchemy.ext.asyncio import AsyncSession
from core import decode_access_token
from services import register_organization_owner, authenticate_user, issue_access_token

from db import get_db,close_db,check_connection
from typing import Annotated,List,Optional,Any

from fastapi import Depends,HTTPException,status,APIRouter

settings = get_config()

bearer_schema = HTTPBearer(auto_error=True)

database_session = Annotated[
    AsyncSession,
    Depends(get_db)]


async def get_current_user(
        credentials : Annotated[HTTPAuthorizationCredentials,Depends(bearer_schema)],
        session : database_session
):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication error",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(payload["sub"])
        organization_id = UUID(payload["org"])
    except Exception as e:
        raise unauthorized

    statement = (
        select(User)
        .join(
            Organization,
            User.organization_id == Organization.id,
        )
        .where(
            User.id == user_id,
            User.organization_id == organization_id,
            User.is_active.is_(True),
            Organization.is_active.is_(True),
        )
    )

    result = await session.execute(statement)

    user = result.scalar_one_or_none()

    if user is None:
        raise unauthorized

    return user

current_user = Annotated[
    User,
    Depends(get_current_user)
    ]

def require_roles(
    *allowed_roles: str,
):

    async def role_checker(
        current_user: current_user
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return role_checker