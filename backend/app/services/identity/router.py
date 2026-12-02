"""Identity Service FastAPI router."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.dependencies import get_current_user
from app.models.auth import User
from app.services.identity.schemas import (
    EmailIntelligenceRequest,
    IMEIValidationRequest,
    IPIntelligenceRequest,
    IdentityResponse,
    PhoneIntelligenceRequest,
    UsernameIntelligenceRequest,
)
from app.services.identity.service import IdentityService

router = APIRouter(prefix="/identity", tags=["identity"])


@router.post("/phone", response_model=IdentityResponse)
async def phone_intelligence(
    payload: PhoneIntelligenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    service = IdentityService(db)
    return await service.investigate_phone(
        user_id=current_user.id,
        user_role=current_user.role_name,
        phone_number=payload.phone_number,
        default_region=payload.default_region,
    )


@router.post("/email", response_model=IdentityResponse)
async def email_intelligence(
    payload: EmailIntelligenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    service = IdentityService(db)
    return await service.investigate_email(
        user_id=current_user.id,
        user_role=current_user.role_name,
        email=payload.email,
        check_dns=payload.check_dns,
    )


@router.post("/username", response_model=IdentityResponse)
async def username_intelligence(
    payload: UsernameIntelligenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    service = IdentityService(db)
    return await service.investigate_username(
        user_id=current_user.id,
        user_role=current_user.role_name,
        username=payload.username,
        platforms=payload.platforms,
    )


@router.post("/ip", response_model=IdentityResponse)
async def ip_intelligence(
    payload: IPIntelligenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    service = IdentityService(db)
    return await service.investigate_ip(
        user_id=current_user.id,
        user_role=current_user.role_name,
        ip_address=payload.ip_address,
    )


@router.post("/imei", response_model=IdentityResponse)
async def imei_validation(
    payload: IMEIValidationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> IdentityResponse:
    service = IdentityService(db)
    return await service.investigate_imei(
        user_id=current_user.id,
        user_role=current_user.role_name,
        imei=payload.imei,
    )
