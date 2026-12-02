"""Authentication, registration, refresh token rotation, and session management API."""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.permissions import AccountStatus, RoleName
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.auth import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.auth_repository import AuthRepository

router = APIRouter(prefix="/auth", tags=["authentication"])


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    session_id: str


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    role: str
    status: str
    mfa_enabled: bool
    created_at: datetime


class SessionResponse(BaseModel):
    id: str
    user_agent: str | None
    ip_address: str | None
    expires_at: datetime
    revoked_at: datetime | None
    created_at: datetime


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
) -> UserResponse:
    """Register a new PUBLIC_USER account with Argon2id password hashing."""
    repo = AuthRepository(db)
    audit = AuditRepository(db)

    if await repo.get_user_by_email(payload.email):
        raise ConflictError("Email is already registered")
    if await repo.get_user_by_username(payload.username):
        raise ConflictError("Username is already taken")

    role = await repo.get_or_create_role(RoleName.PUBLIC_USER)
    user = await repo.create_user(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=role,
    )

    await audit.append(
        event_type="user_registered",
        action="register",
        status="success",
        actor_user_id=user.id,
        actor_role=user.role_name,
        resource_type="user",
        resource_id=user.id,
        ip_address=request.client.host if request.client else None,
    )

    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role_name,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        created_at=user.created_at,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
) -> TokenResponse:
    """Authenticate user and issue short-lived JWT access token + rotating refresh token."""
    settings = get_settings()
    repo = AuthRepository(db)
    audit = AuditRepository(db)
    client_ip = request.client.host if request.client else None

    user = await repo.get_user_by_email(payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        await audit.append(
            event_type="auth_login",
            action="login",
            status="failed",
            ip_address=client_ip,
            details={"reason": "invalid_credentials"},
        )
        await db.commit()
        raise AuthenticationError("Invalid email or password")

    if user.status != AccountStatus.ACTIVE.value:
        await audit.append(
            event_type="auth_login",
            action="login",
            status="denied",
            actor_user_id=user.id,
            actor_role=user.role_name,
            ip_address=client_ip,
            details={"reason": f"account_{user.status}"},
        )
        await db.commit()
        raise AuthenticationError(f"Account is {user.status}")

    raw_refresh = generate_refresh_token()
    family_id = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    session = await repo.create_session(
        user_id=user.id,
        family_id=family_id,
        refresh_token_hash=hash_token(raw_refresh),
        expires_at=expires_at,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip,
    )

    access_token = create_access_token(
        subject=user.id,
        role=user.role_name,
        session_id=session.id,
    )

    await audit.append(
        event_type="auth_login",
        action="login",
        status="success",
        actor_user_id=user.id,
        actor_role=user.role_name,
        resource_type="user_session",
        resource_id=session.id,
        ip_address=client_ip,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        session_id=session.id,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    payload: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_async_db),
) -> TokenResponse:
    """Rotate refresh token. Detects token reuse and revokes the entire token family."""
    settings = get_settings()
    repo = AuthRepository(db)
    audit = AuditRepository(db)
    client_ip = request.client.host if request.client else None

    token_hash = hash_token(payload.refresh_token)
    existing = await repo.get_session_by_token_hash(token_hash)

    if existing is None:
        raise AuthenticationError("Invalid refresh token")

    # Reuse detection: if a previously rotated/revoked token is presented, revoke entire family
    if existing.revoked_at is not None:
        await repo.revoke_token_family(existing.family_id)
        await audit.append(
            event_type="refresh_token_reuse_detected",
            action="refresh",
            status="revoked_family",
            actor_user_id=existing.user_id,
            resource_type="user_session",
            resource_id=existing.id,
            ip_address=client_ip,
        )
        await db.commit()
        raise AuthenticationError("Refresh token reuse detected; session family revoked")

    if _ensure_utc(existing.expires_at) <= datetime.now(timezone.utc):
        await repo.revoke_session(existing)
        await db.commit()
        raise AuthenticationError("Refresh token has expired")

    user = await repo.get_user_by_id(existing.user_id)
    if user is None or user.status != AccountStatus.ACTIVE.value:
        await repo.revoke_session(existing)
        await db.commit()
        raise AuthenticationError("User account is inactive")

    new_raw_refresh = generate_refresh_token()
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    new_session = await repo.create_session(
        user_id=user.id,
        family_id=existing.family_id,
        refresh_token_hash=hash_token(new_raw_refresh),
        expires_at=expires_at,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip,
    )
    await repo.revoke_session(existing, replaced_by_id=new_session.id)

    access_token = create_access_token(
        subject=user.id,
        role=user.role_name,
        session_id=new_session.id,
    )

    await audit.append(
        event_type="auth_refresh",
        action="refresh",
        status="success",
        actor_user_id=user.id,
        actor_role=user.role_name,
        resource_type="user_session",
        resource_id=new_session.id,
        ip_address=client_ip,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        session_id=new_session.id,
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    payload: LogoutRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    """Revoke the provided refresh token session."""
    repo = AuthRepository(db)
    audit = AuditRepository(db)
    session = await repo.get_session_by_token_hash(hash_token(payload.refresh_token))
    if session is not None and session.user_id == current_user.id and session.revoked_at is None:
        await repo.revoke_session(session)

    await audit.append(
        event_type="auth_logout",
        action="logout",
        status="success",
        actor_user_id=current_user.id,
        actor_role=current_user.role_name,
        ip_address=request.client.host if request.client else None,
    )
    return {"success": True, "message": "Logged out"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return current authenticated user profile."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        role=current_user.role_name,
        status=current_user.status,
        mfa_enabled=current_user.mfa_enabled,
        created_at=current_user.created_at,
    )


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[SessionResponse]:
    """List current user's sessions."""
    repo = AuthRepository(db)
    sessions = await repo.list_user_sessions(current_user.id)
    return [
        SessionResponse(
            id=s.id,
            user_agent=s.user_agent,
            ip_address=s.ip_address,
            expires_at=s.expires_at,
            revoked_at=s.revoked_at,
            created_at=s.created_at,
        )
        for s in sessions
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_200_OK)
async def revoke_user_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    """Revoke a specific session owned by the current user."""
    repo = AuthRepository(db)
    session = await repo.get_session_by_id(session_id)
    if session is None or session.user_id != current_user.id:
        raise NotFoundError("Session not found")
    if session.revoked_at is None:
        await repo.revoke_session(session)
    return {"success": True, "session_id": session_id}
