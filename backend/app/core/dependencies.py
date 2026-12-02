"""FastAPI authentication and RBAC dependencies."""

from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.permissions import AccountStatus, RoleName
from app.core.security import decode_access_token
from app.models.auth import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.auth_repository import AuthRepository

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_async_db),
) -> User:
    """Validate Bearer JWT access token, check session revocation and user status."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing bearer access token")

    payload = decode_access_token(credentials.credentials)
    user_id = payload["sub"]
    session_id = payload["sid"]

    repo = AuthRepository(db)
    user = await repo.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("User not found")

    if user.status != AccountStatus.ACTIVE.value:
        raise AuthenticationError(f"Account is {user.status}")

    session = await repo.get_session_by_id(session_id)
    if session is None or session.revoked_at is not None:
        raise AuthenticationError("Session has been revoked")

    return user


def require_roles(*allowed_roles: RoleName) -> Callable[..., User]:
    """Dependency factory enforcing RBAC role membership with audit logging on denial."""
    allowed_values = {r.value for r in allowed_roles}

    async def _role_checker(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_async_db),
    ) -> User:
        if current_user.role_name not in allowed_values:
            audit = AuditRepository(db)
            await audit.append(
                event_type="authorization_failed",
                action=f"{request.method} {request.url.path}",
                status="denied",
                actor_user_id=current_user.id,
                actor_role=current_user.role_name,
                ip_address=request.client.host if request.client else None,
                details={"required_roles": sorted(allowed_values)},
            )
            await db.commit()
            raise AuthorizationError("You do not have permission to perform this action")
        return current_user

    return _role_checker
