"""Add consent-based people location sharing tables.

Revision ID: a1b2c3d4e5f6
Revises: dc86392a786b
Create Date: 2026-12-03 12:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "dc86392a786b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "location_invitations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("inviter_user_id", sa.String(length=36), nullable=False),
        sa.Column("relationship_label", sa.String(length=64), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accepted_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["accepted_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["inviter_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_location_invitations_inviter_user_id", "location_invitations", ["inviter_user_id"])
    op.create_index("ix_location_invitations_token_hash", "location_invitations", ["token_hash"], unique=True)
    op.create_index("ix_loc_inv_inviter_created", "location_invitations", ["inviter_user_id", "created_at"])

    op.create_table(
        "location_connections",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("requester_user_id", sa.String(length=36), nullable=False),
        sa.Column("recipient_user_id", sa.String(length=36), nullable=False),
        sa.Column("requester_label", sa.String(length=64), nullable=True),
        sa.Column("recipient_label", sa.String(length=64), nullable=True),
        sa.Column("connection_status", sa.String(length=32), nullable=False),
        sa.Column("share_to_requester", sa.Boolean(), nullable=False),
        sa.Column("share_to_recipient", sa.Boolean(), nullable=False),
        sa.Column("history_to_requester", sa.Boolean(), nullable=False),
        sa.Column("history_to_recipient", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requester_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_location_connections_requester_user_id", "location_connections", ["requester_user_id"])
    op.create_index("ix_location_connections_recipient_user_id", "location_connections", ["recipient_user_id"])
    op.create_index("ix_location_connections_connection_status", "location_connections", ["connection_status"])
    op.create_index("ix_loc_conn_pair", "location_connections", ["requester_user_id", "recipient_user_id"])

    op.create_table(
        "location_sharing_preferences",
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("sharing_status", sa.String(length=32), nullable=False),
        sa.Column("precision_mode", sa.String(length=32), nullable=False),
        sa.Column("allow_history_sharing", sa.Boolean(), nullable=False),
        sa.Column("allow_background_sharing", sa.Boolean(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )


def downgrade() -> None:
    op.drop_table("location_sharing_preferences")
    op.drop_index("ix_loc_conn_pair", table_name="location_connections")
    op.drop_index("ix_location_connections_connection_status", table_name="location_connections")
    op.drop_index("ix_location_connections_recipient_user_id", table_name="location_connections")
    op.drop_index("ix_location_connections_requester_user_id", table_name="location_connections")
    op.drop_table("location_connections")
    op.drop_index("ix_loc_inv_inviter_created", table_name="location_invitations")
    op.drop_index("ix_location_invitations_token_hash", table_name="location_invitations")
    op.drop_index("ix_location_invitations_inviter_user_id", table_name="location_invitations")
    op.drop_table("location_invitations")
