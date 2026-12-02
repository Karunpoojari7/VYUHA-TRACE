"""Location Service FastAPI router."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.services.location.models import LocationEvent
from app.services.location.schemas import (
    ConsentCreateRequest,
    ConsentResponse,
    DeviceRegisterRequest,
    DeviceResponse,
    GPSIngestRequest,
    IPGeolocationRequest,
    LocationEventResponse,
    LocationSessionCreateRequest,
    LocationSessionResponse,
    PublicLocationEvidenceRequest,
)
from app.services.location.service import LocationService

router = APIRouter(prefix="/location", tags=["location"])


def _to_event_response(ev: LocationEvent) -> LocationEventResponse:
    return LocationEventResponse(
        id=ev.id,
        source_type=ev.source_type,
        precision_level=ev.precision_level,
        latitude=ev.latitude,
        longitude=ev.longitude,
        accuracy_meters=ev.accuracy_meters,
        uncertainty_radius_km=ev.uncertainty_radius_km,
        verification_status=ev.verification_status,
        captured_at=ev.captured_at,
        received_at=ev.received_at,
        retention_expires_at=ev.retention_expires_at,
        provenance=ev.provenance_json,
    )


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def register_device(
    payload: DeviceRegisterRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> DeviceResponse:
    svc = LocationService(db)
    device = await svc.register_device(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )
    return DeviceResponse(
        id=device.id,
        owner_user_id=device.owner_user_id,
        device_name=device.device_name,
        device_type=device.device_type,
        is_active=device.is_active,
        created_at=device.created_at,
    )


@router.get("/devices", response_model=list[DeviceResponse])
async def list_devices(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[DeviceResponse]:
    svc = LocationService(db)
    devices = await svc.repo.list_devices(current_user.id)
    return [
        DeviceResponse(
            id=d.id,
            owner_user_id=d.owner_user_id,
            device_name=d.device_name,
            device_type=d.device_type,
            is_active=d.is_active,
            created_at=d.created_at,
        )
        for d in devices
    ]


@router.post("/consent", response_model=ConsentResponse, status_code=status.HTTP_201_CREATED)
async def create_consent(
    payload: ConsentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> ConsentResponse:
    svc = LocationService(db)
    consent = await svc.create_consent(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )
    return ConsentResponse(
        id=consent.id,
        user_id=consent.user_id,
        device_id=consent.device_id,
        purpose=consent.purpose,
        consent_version=consent.consent_version,
        granted_at=consent.granted_at,
        expires_at=consent.expires_at,
        revoked_at=consent.revoked_at,
    )


@router.get("/consent", response_model=list[ConsentResponse])
async def list_consents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[ConsentResponse]:
    svc = LocationService(db)
    consents = await svc.repo.list_consents(current_user.id)
    return [
        ConsentResponse(
            id=c.id,
            user_id=c.user_id,
            device_id=c.device_id,
            purpose=c.purpose,
            consent_version=c.consent_version,
            granted_at=c.granted_at,
            expires_at=c.expires_at,
            revoked_at=c.revoked_at,
        )
        for c in consents
    ]


@router.delete("/consent/{consent_id}", response_model=ConsentResponse)
async def revoke_consent(
    consent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> ConsentResponse:
    svc = LocationService(db)
    consent = await svc.revoke_consent(
        user_id=current_user.id, user_role=current_user.role_name, consent_id=consent_id
    )
    return ConsentResponse(
        id=consent.id,
        user_id=consent.user_id,
        device_id=consent.device_id,
        purpose=consent.purpose,
        consent_version=consent.consent_version,
        granted_at=consent.granted_at,
        expires_at=consent.expires_at,
        revoked_at=consent.revoked_at,
    )


@router.post("/sessions", response_model=LocationSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_location_session(
    payload: LocationSessionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> LocationSessionResponse:
    svc = LocationService(db)
    session = await svc.create_session(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )
    return LocationSessionResponse(
        id=session.id,
        user_id=session.user_id,
        device_id=session.device_id,
        consent_id=session.consent_id,
        status=session.status,
        started_at=session.started_at,
        stopped_at=session.stopped_at,
        expires_at=session.expires_at,
    )


@router.get("/sessions", response_model=list[LocationSessionResponse])
async def list_location_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[LocationSessionResponse]:
    svc = LocationService(db)
    sessions = await svc.repo.list_sessions(current_user.id)
    return [
        LocationSessionResponse(
            id=s.id,
            user_id=s.user_id,
            device_id=s.device_id,
            consent_id=s.consent_id,
            status=s.status,
            started_at=s.started_at,
            stopped_at=s.stopped_at,
            expires_at=s.expires_at,
        )
        for s in sessions
    ]


@router.post("/sessions/{session_id}/stop", response_model=LocationSessionResponse)
async def stop_location_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> LocationSessionResponse:
    svc = LocationService(db)
    session = await svc.stop_session(
        user_id=current_user.id, user_role=current_user.role_name, session_id=session_id
    )
    return LocationSessionResponse(
        id=session.id,
        user_id=session.user_id,
        device_id=session.device_id,
        consent_id=session.consent_id,
        status=session.status,
        started_at=session.started_at,
        stopped_at=session.stopped_at,
        expires_at=session.expires_at,
    )


@router.post("/gps", response_model=LocationEventResponse, status_code=status.HTTP_201_CREATED)
async def ingest_gps(
    payload: GPSIngestRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> LocationEventResponse:
    svc = LocationService(db)
    event = await svc.ingest_gps(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )
    return _to_event_response(event)


@router.post("/ip")
async def geolocate_ip(
    payload: IPGeolocationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    svc = LocationService(db)
    return await svc.geolocate_ip(
        user_id=current_user.id, user_role=current_user.role_name, ip_address=payload.ip_address
    )


@router.post("/evidence", response_model=LocationEventResponse, status_code=status.HTTP_201_CREATED)
async def submit_public_evidence(
    payload: PublicLocationEvidenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> LocationEventResponse:
    svc = LocationService(db)
    event = await svc.submit_public_evidence(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )
    return _to_event_response(event)


@router.get("/me/latest", response_model=LocationEventResponse)
async def get_my_latest_location(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> LocationEventResponse:
    svc = LocationService(db)
    event = await svc.get_my_latest(user_id=current_user.id, user_role=current_user.role_name)
    if event is None:
        raise NotFoundError("No location events recorded for user")
    return _to_event_response(event)


@router.get("/me/history", response_model=list[LocationEventResponse])
async def get_my_location_history(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[LocationEventResponse]:
    svc = LocationService(db)
    events = await svc.get_my_history(
        user_id=current_user.id, user_role=current_user.role_name, limit=limit
    )
    return [_to_event_response(e) for e in events]
