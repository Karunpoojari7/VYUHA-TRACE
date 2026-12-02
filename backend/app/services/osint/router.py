"""OSINT Service FastAPI router."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.dependencies import get_current_user
from app.models.auth import User
from app.services.osint.schemas import OsintJobCreateRequest, OsintJobResponse
from app.services.osint.service import OsintService

router = APIRouter(prefix="/osint", tags=["osint"])


@router.post("/jobs", response_model=OsintJobResponse, status_code=status.HTTP_201_CREATED)
async def create_osint_job(
    payload: OsintJobCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    svc = OsintService(db)
    return await svc.create_and_run_job(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )


@router.get("/jobs", response_model=list[OsintJobResponse])
async def list_osint_jobs(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[OsintJobResponse]:
    svc = OsintService(db)
    return await svc.list_jobs(user_id=current_user.id, limit=limit)


@router.get("/jobs/{job_id}", response_model=OsintJobResponse)
async def get_osint_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    svc = OsintService(db)
    return await svc.get_job_status(user_id=current_user.id, job_id=job_id)


@router.post("/jobs/{job_id}/cancel", response_model=OsintJobResponse)
async def cancel_osint_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> OsintJobResponse:
    svc = OsintService(db)
    return await svc.cancel_job(
        user_id=current_user.id, user_role=current_user.role_name, job_id=job_id
    )
