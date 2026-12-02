"""AI Service FastAPI router."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.dependencies import get_current_user
from app.models.auth import User
from app.services.ai.schemas import (
    AIAnalysisResult,
    AIAnalyzeRequest,
    AIAskRequest,
    AIAskResponse,
    AIReportRequest,
    AIReportResponse,
)
from app.services.ai.service import AIService

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status")
async def ai_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    svc = AIService(db)
    return await svc.status()


@router.post("/analyze", response_model=AIAnalysisResult)
async def ai_analyze(
    payload: AIAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> AIAnalysisResult:
    svc = AIService(db)
    return await svc.analyze(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )


@router.post("/report", response_model=AIReportResponse)
async def ai_report(
    payload: AIReportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> AIReportResponse:
    svc = AIService(db)
    return await svc.generate_report(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )


@router.get("/reports", response_model=list[AIReportResponse])
async def list_ai_reports(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[AIReportResponse]:
    svc = AIService(db)
    return await svc.list_reports(user_id=current_user.id, limit=limit)


@router.post("/ask", response_model=AIAskResponse)
async def ai_ask(
    payload: AIAskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> AIAskResponse:
    svc = AIService(db)
    return await svc.ask(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )
