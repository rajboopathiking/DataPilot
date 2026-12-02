import email
from typing import Annotated
from db import User,Organization
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter,HTTPException,status,Depends
from api.deps import current_user,get_current_user,database_session,require_roles
from core import get_config
from schemas.auth import RegisterRequest,UserResponse,LoginRequest,TokenResponse
from services.auth_service import (authenticate_user,register_organization_owner,issue_access_token,
                                   AuthenticationError,RegistrationConflictError)
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

settings = get_config()

def build_token_response(user):
    return TokenResponse(
        access_token=issue_access_token(user),
        expires_in=settings.access_token_expiry_minutes*60,
        user=UserResponse.model_validate(user)
    )


@router.post("/register")
async def register(
        request : RegisterRequest,
        session : database_session 
):
    try:
        user = await register_organization_owner(
            session=session,
            organization_name=request.organization_name,
            organization_slug=request.organization_slug,
            full_name=request.full_name,
            email=str(request.email),
            password=request.password,
        )

        return build_token_response(user)
    except RegistrationConflictError as e:
        raise HTTPException(status_code=409,detail="account already exists")

@router.post("/login")
async def login(request:LoginRequest,session:database_session):
    try:
        user = await authenticate_user(session=session,
                                       organization_slug=request.organization_slug,
                                    email=(request.email),
                                    password=request.password
        )
        return build_token_response(user)
    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid organization, email, or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

@router.get("/me", response_model=UserResponse)
async def get_profile(currentUser : current_user):
    return currentUser

@router.get("/admin_check")
async def admin_check(current_user : Annotated[User,Depends(require_roles("owner","admin"))]):
    return {
        "message": "Administrative access granted.",
    }
