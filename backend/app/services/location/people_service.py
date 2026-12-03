"""Consent-based people location-sharing service with strict isolation and audit logging."""

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError, ValidationError
from app.core.security import hash_token
from app.models.auth import User
from app.repositories.audit_repository import AuditRepository
from app.services.location.models import (
    LocationConnection,
    LocationEvent,
    LocationInvitation,
    LocationSharingPreference,
)
from app.services.location.people_schemas import (
    ConnectionPermissionsRequest,
    ConnectionResponse,
    ContactHistoryItemResponse,
    InvitationCreateRequest,
    InvitationCreateResponse,
    InvitationPreviewResponse,
    InvitationSummaryResponse,
    SharedContactLocationResponse,
    SharingControlRequest,
    SharingStatusResponse,
)

LIVE_THRESHOLD_SECONDS = 120
STALE_THRESHOLD_SECONDS = 900


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def _effective_sharing_status(pref: LocationSharingPreference | None, now: datetime) -> str:
    if pref is None:
        return "stopped"
    if pref.sharing_status == "active" and pref.expires_at is not None:
        if _ensure_utc(pref.expires_at) <= now:
            return "stopped"
    return pref.sharing_status


def _compute_freshness(sharing_status: str, captured_at: datetime | None, now: datetime) -> str:
    if sharing_status == "paused":
        return "paused"
    if sharing_status != "active":
        return "stopped"
    if captured_at is None:
        return "stopped"
    age = (now - _ensure_utc(captured_at)).total_seconds()
    if age <= LIVE_THRESHOLD_SECONDS:
        return "live"
    if age <= STALE_THRESHOLD_SECONDS:
        return "last_known"
    return "stale"


class PeopleLocationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.audit = AuditRepository(db)

    async def _get_or_create_pref(self, user_id: str) -> LocationSharingPreference:
        pref = (
            await self.db.execute(
                select(LocationSharingPreference).where(
                    LocationSharingPreference.user_id == user_id
                )
            )
        ).scalar_one_or_none()
        if pref is None:
            pref = LocationSharingPreference(user_id=user_id, sharing_status="stopped")
            self.db.add(pref)
            await self.db.flush()
        return pref

    async def create_invitation(
        self, *, user_id: str, user_role: str, payload: InvitationCreateRequest
    ) -> InvitationCreateResponse:
        raw_token = secrets.token_urlsafe(18)
        now = _utcnow()
        inv = LocationInvitation(
            inviter_user_id=user_id,
            relationship_label=payload.relationship_label.strip()
            if payload.relationship_label
            else None,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(hours=payload.expires_in_hours),
        )
        self.db.add(inv)
        await self.db.flush()
        await self.audit.append(
            event_type="location_invitation_created",
            action="create_invitation",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_invitation",
            resource_id=inv.id,
        )
        return InvitationCreateResponse(
            id=inv.id,
            invitation_token=raw_token,
            relationship_label=inv.relationship_label,
            expires_at=inv.expires_at,
            created_at=inv.created_at,
        )

    async def list_invitations(self, *, user_id: str) -> list[InvitationSummaryResponse]:
        now = _utcnow()
        rows = list(
            (
                await self.db.execute(
                    select(LocationInvitation)
                    .where(LocationInvitation.inviter_user_id == user_id)
                    .order_by(LocationInvitation.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        out: list[InvitationSummaryResponse] = []
        for inv in rows:
            if inv.revoked_at is not None:
                st = "revoked"
            elif inv.accepted_at is not None:
                st = "accepted"
            elif inv.rejected_at is not None:
                st = "rejected"
            elif _ensure_utc(inv.expires_at) <= now:
                st = "expired"
            else:
                st = "pending"
            out.append(
                InvitationSummaryResponse(
                    id=inv.id,
                    relationship_label=inv.relationship_label,
                    status=st,
                    expires_at=inv.expires_at,
                    accepted_at=inv.accepted_at,
                    rejected_at=inv.rejected_at,
                    revoked_at=inv.revoked_at,
                    created_at=inv.created_at,
                )
            )
        return out

    async def _resolve_valid_invitation(self, token: str) -> LocationInvitation:
        inv = (
            await self.db.execute(
                select(LocationInvitation).where(
                    LocationInvitation.token_hash == hash_token(token.strip())
                )
            )
        ).scalar_one_or_none()
        if inv is None:
            raise NotFoundError("Invitation not found or invalid")
        if inv.revoked_at is not None:
            raise ValidationError("Invitation has been revoked")
        if inv.accepted_at is not None or inv.rejected_at is not None:
            raise ConflictError("Invitation has already been used")
        if _ensure_utc(inv.expires_at) <= _utcnow():
            raise ValidationError("Invitation has expired")
        return inv

    async def preview_invitation(self, *, token: str) -> InvitationPreviewResponse:
        inv = await self._resolve_valid_invitation(token)
        inviter = (
            await self.db.execute(select(User).where(User.id == inv.inviter_user_id))
        ).scalar_one()
        return InvitationPreviewResponse(
            invitation_id=inv.id,
            inviter_username=inviter.username,
            relationship_label=inv.relationship_label,
            expires_at=inv.expires_at,
        )

    async def accept_invitation(
        self,
        *,
        user_id: str,
        user_role: str,
        token: str,
        recipient_label: str | None = None,
    ) -> ConnectionResponse:
        inv = await self._resolve_valid_invitation(token)
        if inv.inviter_user_id == user_id:
            raise ValidationError("Cannot accept your own invitation")

        # Check if active connection already exists between these two users
        existing = (
            await self.db.execute(
                select(LocationConnection).where(
                    LocationConnection.connection_status == "accepted",
                    or_(
                        and_(
                            LocationConnection.requester_user_id == inv.inviter_user_id,
                            LocationConnection.recipient_user_id == user_id,
                        ),
                        and_(
                            LocationConnection.requester_user_id == user_id,
                            LocationConnection.recipient_user_id == inv.inviter_user_id,
                        ),
                    ),
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            raise ConflictError("Connection already exists between these users")

        now = _utcnow()
        inv.accepted_at = now
        inv.accepted_by_user_id = user_id

        conn = LocationConnection(
            requester_user_id=inv.inviter_user_id,
            recipient_user_id=user_id,
            requester_label=inv.relationship_label,
            recipient_label=recipient_label.strip() if recipient_label else None,
            connection_status="accepted",
            share_to_requester=False,
            share_to_recipient=False,
            history_to_requester=False,
            history_to_recipient=False,
            accepted_at=now,
        )
        self.db.add(conn)
        await self.db.flush()

        await self.audit.append(
            event_type="location_invitation_accepted",
            action="accept_invitation",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_connection",
            resource_id=conn.id,
        )

        inviter = (
            await self.db.execute(select(User).where(User.id == inv.inviter_user_id))
        ).scalar_one()
        return ConnectionResponse(
            id=conn.id,
            contact_user_id=inviter.id,
            contact_username=inviter.username,
            relationship_label=conn.recipient_label or conn.requester_label,
            connection_status=conn.connection_status,
            sharing_to_me=False,
            i_share_with_them=False,
            history_to_me=False,
            i_share_history_with_them=False,
            contact_sharing_status="stopped",
            accepted_at=conn.accepted_at,
        )

    async def reject_invitation(
        self, *, user_id: str, user_role: str, token: str
    ) -> dict:
        inv = await self._resolve_valid_invitation(token)
        if inv.inviter_user_id == user_id:
            raise ValidationError("Use revoke for your own invitation")
        inv.rejected_at = _utcnow()
        await self.db.flush()
        await self.audit.append(
            event_type="location_invitation_rejected",
            action="reject_invitation",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_invitation",
            resource_id=inv.id,
        )
        return {"success": True, "invitation_id": inv.id, "status": "rejected"}

    async def revoke_invitation(
        self, *, user_id: str, user_role: str, invitation_id: str
    ) -> dict:
        inv = (
            await self.db.execute(
                select(LocationInvitation).where(LocationInvitation.id == invitation_id)
            )
        ).scalar_one_or_none()
        if inv is None or inv.inviter_user_id != user_id:
            raise NotFoundError("Invitation not found")
        if inv.revoked_at is None:
            inv.revoked_at = _utcnow()
            await self.db.flush()
        await self.audit.append(
            event_type="location_invitation_revoked",
            action="revoke_invitation",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_invitation",
            resource_id=inv.id,
        )
        return {"success": True, "invitation_id": inv.id, "status": "revoked"}

    async def list_connections(self, *, user_id: str) -> list[ConnectionResponse]:
        now = _utcnow()
        conns = list(
            (
                await self.db.execute(
                    select(LocationConnection)
                    .where(
                        LocationConnection.connection_status == "accepted",
                        or_(
                            LocationConnection.requester_user_id == user_id,
                            LocationConnection.recipient_user_id == user_id,
                        ),
                    )
                    .order_by(LocationConnection.accepted_at.desc())
                )
            )
            .scalars()
            .all()
        )
        out: list[ConnectionResponse] = []
        for c in conns:
            is_requester = c.requester_user_id == user_id
            other_id = c.recipient_user_id if is_requester else c.requester_user_id
            other = (await self.db.execute(select(User).where(User.id == other_id))).scalar_one()
            pref = (
                await self.db.execute(
                    select(LocationSharingPreference).where(
                        LocationSharingPreference.user_id == other_id
                    )
                )
            ).scalar_one_or_none()
            out.append(
                ConnectionResponse(
                    id=c.id,
                    contact_user_id=other.id,
                    contact_username=other.username,
                    relationship_label=c.requester_label if is_requester else (c.recipient_label or c.requester_label),
                    connection_status=c.connection_status,
                    sharing_to_me=c.share_to_requester if is_requester else c.share_to_recipient,
                    i_share_with_them=c.share_to_recipient if is_requester else c.share_to_requester,
                    history_to_me=c.history_to_requester if is_requester else c.history_to_recipient,
                    i_share_history_with_them=c.history_to_recipient if is_requester else c.history_to_requester,
                    contact_sharing_status=_effective_sharing_status(pref, now),
                    accepted_at=c.accepted_at,
                )
            )
        return out

    async def update_connection_permissions(
        self,
        *,
        user_id: str,
        user_role: str,
        connection_id: str,
        payload: ConnectionPermissionsRequest,
    ) -> ConnectionResponse:
        c = (
            await self.db.execute(
                select(LocationConnection).where(LocationConnection.id == connection_id)
            )
        ).scalar_one_or_none()
        if c is None or c.connection_status != "accepted":
            raise NotFoundError("Connection not found")
        if user_id not in (c.requester_user_id, c.recipient_user_id):
            raise AuthorizationError("Not authorized to update this connection")

        is_requester = c.requester_user_id == user_id
        if payload.share_my_location is not None:
            if is_requester:
                c.share_to_recipient = payload.share_my_location
            else:
                c.share_to_requester = payload.share_my_location
        if payload.share_my_history is not None:
            if is_requester:
                c.history_to_recipient = payload.share_my_history
            else:
                c.history_to_requester = payload.share_my_history
        if payload.relationship_label is not None:
            lbl = payload.relationship_label.strip() or None
            if is_requester:
                c.requester_label = lbl
            else:
                c.recipient_label = lbl

        await self.db.flush()
        await self.audit.append(
            event_type="location_connection_permissions_updated",
            action="update_connection_permissions",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_connection",
            resource_id=c.id,
        )
        all_conns = await self.list_connections(user_id=user_id)
        return next(item for item in all_conns if item.id == c.id)

    async def remove_connection(
        self, *, user_id: str, user_role: str, connection_id: str
    ) -> dict:
        c = (
            await self.db.execute(
                select(LocationConnection).where(LocationConnection.id == connection_id)
            )
        ).scalar_one_or_none()
        if c is None:
            raise NotFoundError("Connection not found")
        if user_id not in (c.requester_user_id, c.recipient_user_id):
            raise AuthorizationError("Not authorized to remove this connection")

        c.connection_status = "removed"
        c.share_to_requester = False
        c.share_to_recipient = False
        c.history_to_requester = False
        c.history_to_recipient = False
        c.revoked_at = _utcnow()
        await self.db.flush()
        await self.audit.append(
            event_type="location_connection_removed",
            action="remove_connection",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_connection",
            resource_id=c.id,
        )
        return {"success": True, "connection_id": c.id, "status": "removed"}

    async def get_sharing_status(self, *, user_id: str) -> SharingStatusResponse:
        pref = await self._get_or_create_pref(user_id)
        now = _utcnow()
        eff = _effective_sharing_status(pref, now)
        if eff != pref.sharing_status:
            pref.sharing_status = eff
            pref.stopped_at = now
            await self.db.flush()
        return SharingStatusResponse(
            sharing_status=pref.sharing_status,
            precision_mode=pref.precision_mode,
            allow_history_sharing=pref.allow_history_sharing,
            allow_background_sharing=pref.allow_background_sharing,
            started_at=pref.started_at,
            expires_at=pref.expires_at,
            paused_at=pref.paused_at,
            stopped_at=pref.stopped_at,
        )

    async def control_sharing(
        self, *, user_id: str, user_role: str, payload: SharingControlRequest
    ) -> SharingStatusResponse:
        pref = await self._get_or_create_pref(user_id)
        now = _utcnow()

        if payload.precision_mode is not None:
            pref.precision_mode = payload.precision_mode
        if payload.allow_history_sharing is not None:
            pref.allow_history_sharing = payload.allow_history_sharing
        if payload.allow_background_sharing is not None:
            pref.allow_background_sharing = payload.allow_background_sharing

        if payload.action == "start":
            pref.sharing_status = "active"
            pref.started_at = now
            pref.paused_at = None
            pref.stopped_at = None
            pref.expires_at = (
                now + timedelta(minutes=payload.duration_minutes)
                if payload.duration_minutes is not None
                else None
            )
        elif payload.action == "pause":
            if pref.sharing_status == "active":
                pref.sharing_status = "paused"
                pref.paused_at = now
        elif payload.action == "resume":
            if pref.sharing_status == "paused":
                if pref.expires_at is not None and _ensure_utc(pref.expires_at) <= now:
                    raise ValidationError("Sharing session has already expired; start a new session")
                pref.sharing_status = "active"
                pref.paused_at = None
        elif payload.action == "stop":
            pref.sharing_status = "stopped"
            pref.stopped_at = now

        pref.updated_at = now
        await self.db.flush()

        await self.audit.append(
            event_type="location_sharing_controlled",
            action=f"sharing_{payload.action}",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            details={"sharing_status": pref.sharing_status, "precision": pref.precision_mode},
        )
        return await self.get_sharing_status(user_id=user_id)

    async def get_shared_locations(
        self, *, user_id: str
    ) -> list[SharedContactLocationResponse]:
        now = _utcnow()
        conns = await self.list_connections(user_id=user_id)
        out: list[SharedContactLocationResponse] = []

        for c in conns:
            if not c.sharing_to_me:
                continue
            pref = (
                await self.db.execute(
                    select(LocationSharingPreference).where(
                        LocationSharingPreference.user_id == c.contact_user_id
                    )
                )
            ).scalar_one_or_none()
            eff_status = _effective_sharing_status(pref, now)
            # Only return coordinates when contact has enabled sharing (active/paused)
            # If stopped/expired, do NOT expose coordinates
            if eff_status == "stopped":
                out.append(
                    SharedContactLocationResponse(
                        connection_id=c.id,
                        contact_user_id=c.contact_user_id,
                        contact_username=c.contact_username,
                        relationship_label=c.relationship_label,
                        sharing_status="stopped",
                        freshness="stopped",
                        precision_level=pref.precision_mode if pref else "precise",
                        history_enabled=False,
                    )
                )
                continue

            ev = (
                await self.db.execute(
                    select(LocationEvent)
                    .where(
                        LocationEvent.user_id == c.contact_user_id,
                        LocationEvent.source_type == "authorized_gps",
                        LocationEvent.retention_expires_at > now,
                    )
                    .order_by(LocationEvent.captured_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()

            precision = pref.precision_mode if pref else "precise"
            lat = ev.latitude if ev else None
            lon = ev.longitude if ev else None
            if lat is not None and lon is not None and precision == "approximate":
                lat = round(lat, 2)
                lon = round(lon, 2)

            freshness = _compute_freshness(
                eff_status, ev.captured_at if ev else None, now
            )
            out.append(
                SharedContactLocationResponse(
                    connection_id=c.id,
                    contact_user_id=c.contact_user_id,
                    contact_username=c.contact_username,
                    relationship_label=c.relationship_label,
                    sharing_status=eff_status,
                    freshness=freshness,
                    precision_level=precision,
                    latitude=lat,
                    longitude=lon,
                    accuracy_meters=ev.accuracy_meters if ev else None,
                    captured_at=ev.captured_at if ev else None,
                    history_enabled=(
                        c.history_to_me
                        and bool(pref and pref.allow_history_sharing)
                    ),
                )
            )
        return out

    async def get_contact_history(
        self,
        *,
        user_id: str,
        user_role: str,
        connection_id: str,
        date_str: str | None = None,
        limit: int = 50,
    ) -> list[ContactHistoryItemResponse]:
        c = (
            await self.db.execute(
                select(LocationConnection).where(LocationConnection.id == connection_id)
            )
        ).scalar_one_or_none()
        if c is None or c.connection_status != "accepted":
            raise NotFoundError("Connection not found")
        if user_id not in (c.requester_user_id, c.recipient_user_id):
            raise NotFoundError("Connection not found")

        is_requester = c.requester_user_id == user_id
        other_id = c.recipient_user_id if is_requester else c.requester_user_id
        history_allowed_conn = c.history_to_requester if is_requester else c.history_to_recipient
        pref = (
            await self.db.execute(
                select(LocationSharingPreference).where(
                    LocationSharingPreference.user_id == other_id
                )
            )
        ).scalar_one_or_none()
        if not history_allowed_conn or pref is None or not pref.allow_history_sharing:
            raise AuthorizationError("Contact has not enabled location history sharing")

        now = _utcnow()
        stmt = select(LocationEvent).where(
            LocationEvent.user_id == other_id,
            LocationEvent.source_type == "authorized_gps",
            LocationEvent.retention_expires_at > now,
        )
        if date_str:
            try:
                day = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                stmt = stmt.where(
                    LocationEvent.captured_at >= day,
                    LocationEvent.captured_at < day + timedelta(days=1),
                )
            except ValueError as exc:
                raise ValidationError("date must be YYYY-MM-DD") from exc

        stmt = stmt.order_by(LocationEvent.captured_at.desc()).limit(limit)
        rows = list((await self.db.execute(stmt)).scalars().all())

        await self.audit.append(
            event_type="contact_location_history_viewed",
            action="view_contact_history",
            status="success",
            actor_user_id=user_id,
            actor_role=user_role,
            resource_type="location_connection",
            resource_id=c.id,
        )

        precision = pref.precision_mode
        return [
            ContactHistoryItemResponse(
                id=r.id,
                latitude=round(r.latitude, 2) if precision == "approximate" else r.latitude,
                longitude=round(r.longitude, 2) if precision == "approximate" else r.longitude,
                accuracy_meters=r.accuracy_meters,
                precision_level=precision,
                captured_at=r.captured_at,
                retention_expires_at=r.retention_expires_at,
            )
            for r in rows
        ]
