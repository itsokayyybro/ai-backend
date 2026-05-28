from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user, oauth2_scheme
from app.schemas.auth import UserRegister, UserLogin, TokenResponse, UserResponse
from app.services.auth import register_user, login_user
from app.core.security import verify_token, create_access_token
from app.models.user import User
from app.config import get_settings
from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie, Request
from app.core.rate_limiter import limiter

settings = get_settings()

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register new user",
    description="Create a new user account. Returns user profile without sensitive data."
)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    user = await register_user(data, db)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and get tokens",
    description="Authenticate with email and password. Returns JWT access token and sets httpOnly refresh token cookie."
)
async def login(data: UserLogin, response: Response, db: AsyncSession = Depends(get_db)):
    result = await login_user(data.email, data.password, db)

    is_production = settings.ENVIRONMENT == "production"

    response.set_cookie(
        key="refresh_token",
        value=result["refresh_token"],
        httponly=True,
        secure=is_production,
        samesite="strict" if is_production else "lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(access_token=result["access_token"])


@router.post("/refresh", response_model=TokenResponse)
async def refresh(refresh_token: Optional[str] = Cookie(None)):
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing"
        )

    payload = verify_token(refresh_token, "refresh")

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    token_data = {"sub": payload["sub"], "email": payload["email"]}
    new_access_token = create_access_token(token_data)

    return TokenResponse(access_token=new_access_token)


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(key="refresh_token")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user