"""Location Service FastAPI router."""

import asyncio

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import get_async_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.core.security import decode_access_token
from app.models.auth import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.auth_repository import AuthRepository
from app.services.location.models import LocationEvent
from app.services.location.people_schemas import (
    ConnectionPermissionsRequest,
    ConnectionResponse,
    ContactHistoryItemResponse,
    InvitationCreateRequest,
    InvitationCreateResponse,
    InvitationPreviewResponse,
    InvitationSummaryResponse,
    InvitationTokenRequest,
    SharedContactLocationResponse,
    SharingControlRequest,
    SharingStatusResponse,
)
from app.services.location.people_service import PeopleLocationService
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


@router.delete("/me/history")
async def delete_my_location_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    """Delete all location history events owned by the authenticated user."""
    res = await db.execute(
        delete(LocationEvent).where(LocationEvent.user_id == current_user.id)
    )
    deleted_count = int(res.rowcount or 0)
    await AuditRepository(db).append(
        event_type="location_history_deleted",
        action="delete_my_location_history",
        status="success",
        actor_user_id=current_user.id,
        actor_role=current_user.role_name,
        resource_type="location_event",
        details={"deleted_count": deleted_count},
    )
    await db.flush()
    return {"success": True, "deleted_count": deleted_count}


# ---------------------------------------------------------------------------
# Consent-based People Location Sharing & Invitations
# ---------------------------------------------------------------------------


@router.post("/invitations", response_model=InvitationCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_location_invitation(
    payload: InvitationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> InvitationCreateResponse:
    return await PeopleLocationService(db).create_invitation(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )


@router.get("/invitations", response_model=list[InvitationSummaryResponse])
async def list_location_invitations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[InvitationSummaryResponse]:
    return await PeopleLocationService(db).list_invitations(user_id=current_user.id)


@router.post("/invitations/preview", response_model=InvitationPreviewResponse)
async def preview_location_invitation(
    payload: InvitationTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> InvitationPreviewResponse:
    return await PeopleLocationService(db).preview_invitation(token=payload.token)


@router.post("/invitations/accept", response_model=ConnectionResponse)
async def accept_location_invitation(
    payload: InvitationTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> ConnectionResponse:
    return await PeopleLocationService(db).accept_invitation(
        user_id=current_user.id,
        user_role=current_user.role_name,
        token=payload.token,
        recipient_label=payload.relationship_label,
    )


@router.post("/invitations/reject")
async def reject_location_invitation(
    payload: InvitationTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    return await PeopleLocationService(db).reject_invitation(
        user_id=current_user.id, user_role=current_user.role_name, token=payload.token
    )


@router.delete("/invitations/{invitation_id}")
async def revoke_location_invitation(
    invitation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    return await PeopleLocationService(db).revoke_invitation(
        user_id=current_user.id, user_role=current_user.role_name, invitation_id=invitation_id
    )


@router.get("/connections", response_model=list[ConnectionResponse])
async def list_location_connections(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[ConnectionResponse]:
    return await PeopleLocationService(db).list_connections(user_id=current_user.id)


@router.patch("/connections/{connection_id}/permissions", response_model=ConnectionResponse)
async def update_connection_permissions(
    connection_id: str,
    payload: ConnectionPermissionsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> ConnectionResponse:
    return await PeopleLocationService(db).update_connection_permissions(
        user_id=current_user.id,
        user_role=current_user.role_name,
        connection_id=connection_id,
        payload=payload,
    )


@router.delete("/connections/{connection_id}")
async def remove_location_connection(
    connection_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> dict:
    return await PeopleLocationService(db).remove_connection(
        user_id=current_user.id, user_role=current_user.role_name, connection_id=connection_id
    )


@router.get("/sharing/status", response_model=SharingStatusResponse)
async def get_sharing_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> SharingStatusResponse:
    return await PeopleLocationService(db).get_sharing_status(user_id=current_user.id)


@router.post("/sharing/control", response_model=SharingStatusResponse)
async def control_sharing(
    payload: SharingControlRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> SharingStatusResponse:
    return await PeopleLocationService(db).control_sharing(
        user_id=current_user.id, user_role=current_user.role_name, payload=payload
    )


@router.get("/people/shared", response_model=list[SharedContactLocationResponse])
async def get_shared_people_locations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[SharedContactLocationResponse]:
    return await PeopleLocationService(db).get_shared_locations(user_id=current_user.id)


@router.get("/people/{connection_id}/history", response_model=list[ContactHistoryItemResponse])
async def get_contact_location_history(
    connection_id: str,
    date: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db),
) -> list[ContactHistoryItemResponse]:
    return await PeopleLocationService(db).get_contact_history(
        user_id=current_user.id,
        user_role=current_user.role_name,
        connection_id=connection_id,
        date_str=date,
        limit=limit,
    )


@router.websocket("/stream")
async def stream_shared_locations(
    websocket: WebSocket,
    db: AsyncSession = Depends(get_async_db),
) -> None:
    """Authenticated WebSocket stream of consented shared contact locations.

    Authenticates via Authorization: Bearer <jwt> header or first-message JSON
    handshake {"token": "<jwt>"} (never via URL query string), re-validates
    token expiry, user status, and per-contact consent on every push, and
    expires the SQLAlchemy identity map each cycle so revocations/pauses
    take effect within 2 seconds.
    """
    auth_header = websocket.headers.get("authorization", "")
    token: str | None = None
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()

    await websocket.accept()
    if not token:
        try:
            handshake = await asyncio.wait_for(websocket.receive_json(), timeout=5.0)
            if isinstance(handshake, dict):
                raw_tok = handshake.get("token")
                if isinstance(raw_tok, str) and raw_tok.strip():
                    token = raw_tok.strip()
        except Exception:
            await websocket.close(code=4401)
            return

    if not token:
        await websocket.close(code=4401)
        return

    try:
        previously_active: set[str] = set()
        while True:
            payload = decode_access_token(token)
            user_id = payload["sub"]
            db.expire_all()
            user = await AuthRepository(db).get_user_by_id(user_id)
            if user is None or user.status != "active":
                await websocket.close(code=4401)
                return

            shared = await PeopleLocationService(db).get_shared_locations(user_id=user.id)
            active_now = {
                item.connection_id
                for item in shared
                if item.freshness in ("live", "stale", "last_known")
            }
            ended = sorted(previously_active - active_now)
            if ended:
                await websocket.send_json(
                    {
                        "type": "sharing_ended",
                        "connection_ids": ended,
                        "reason": "Contact paused, stopped, or revoked location sharing",
                    }
                )
            previously_active = active_now

            await websocket.send_json(
                {
                    "type": "shared_locations",
                    "contacts": [item.model_dump(mode="json") for item in shared],
                }
            )
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
    except Exception:
        try:
            await websocket.close(code=4401)
        except Exception:
            pass
        return
