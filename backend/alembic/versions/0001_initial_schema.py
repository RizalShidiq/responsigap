"""Initial ResponSIGAP schema with idempotent WhatsApp logging

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-14 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=20), primary_key=True),
        sa.Column("nama", sa.String(length=100), nullable=False),
        sa.Column("level", sa.String(length=30), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("telepon", sa.String(length=30), nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("keterangan", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "relawan",
        sa.Column("id", sa.String(length=20), primary_key=True),
        sa.Column("nik", sa.String(length=32), nullable=False),
        sa.Column("nama", sa.String(length=100), nullable=False),
        sa.Column("tanggal_lahir", sa.String(length=20), nullable=False),
        sa.Column("jenis_kelamin", sa.String(length=20), nullable=False),
        sa.Column("alamat", sa.Text(), nullable=False),
        sa.Column("telepon", sa.String(length=30), nullable=False),
        sa.Column("email", sa.String(length=120), nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("keterangan", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_relawan_username", "relawan", ["username"], unique=True)

    op.create_table(
        "incident_clusters",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("location_summary", sa.String(length=255), nullable=False),
        sa.Column("area_name", sa.String(length=100), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("urgency_score", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=25), nullable=False),
        sa.Column("report_count", sa.Integer(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("is_escalated", sa.Boolean(), nullable=False),
        sa.Column("escalation_reason", sa.String(length=255), nullable=False),
        sa.Column("first_reported_at", sa.DateTime(), nullable=True),
        sa.Column("last_reported_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_incident_clusters_code", "incident_clusters", ["code"], unique=True)
    op.create_index("ix_incident_clusters_category", "incident_clusters", ["category"])
    op.create_index("ix_incident_clusters_area_name", "incident_clusters", ["area_name"])

    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("reported_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.String(length=30), nullable=False),
        sa.Column("sender_name", sa.String(length=100), nullable=False),
        sa.Column("sender_phone", sa.String(length=30), nullable=False),
        sa.Column("relawan_id", sa.String(length=20), sa.ForeignKey("relawan.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cluster_id", sa.Integer(), sa.ForeignKey("incident_clusters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("raw_message", sa.Text(), nullable=False),
        sa.Column("what", sa.Text(), nullable=False),
        sa.Column("where", sa.Text(), nullable=False),
        sa.Column("when", sa.Text(), nullable=False),
        sa.Column("who", sa.Text(), nullable=False),
        sa.Column("why", sa.Text(), nullable=False),
        sa.Column("how", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("topic", sa.String(length=150), nullable=False),
        sa.Column("area_name", sa.String(length=100), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("urgency_level", sa.String(length=20), nullable=False),
        sa.Column("urgency_score", sa.Float(), nullable=False),
        sa.Column("urgency_keywords", sa.String(length=255), nullable=False),
        sa.Column("sentiment", sa.String(length=20), nullable=False),
        sa.Column("is_hoax", sa.Boolean(), nullable=False),
        sa.Column("hoax_score", sa.Float(), nullable=False),
        sa.Column("hoax_reason", sa.String(length=255), nullable=False),
        sa.Column("nlp_engine", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=25), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("media_url", sa.String(length=255), nullable=True),
        sa.Column("blurred_media_url", sa.String(length=255), nullable=True),
    )
    op.create_index("ix_reports_code", "reports", ["code"], unique=True)
    op.create_index("ix_reports_reported_at", "reports", ["reported_at"])
    op.create_index("ix_reports_category", "reports", ["category"])
    op.create_index("ix_reports_area_name", "reports", ["area_name"])
    op.create_index("ix_reports_is_hoax", "reports", ["is_hoax"])

    op.create_table(
        "action_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incident_clusters.id", ondelete="CASCADE"), nullable=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id", ondelete="SET NULL"), nullable=True),
        sa.Column("user_id", sa.String(length=20), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action_time", sa.DateTime(), nullable=True),
        sa.Column("assigned_unit", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=25), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
    )

    op.create_table(
        "whatsapp_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("external_message_id", sa.String(length=120), nullable=True),
        sa.Column("received_at", sa.DateTime(), nullable=True),
        sa.Column("sender_name", sa.String(length=100), nullable=False),
        sa.Column("sender_phone", sa.String(length=30), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("media_url", sa.String(length=255), nullable=True),
        sa.Column("is_valid_report", sa.Boolean(), nullable=False),
        sa.Column("is_hoax", sa.Boolean(), nullable=False),
        sa.Column("ai_reply", sa.Text(), nullable=False),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
    )
    op.create_index("ix_whatsapp_logs_external_message_id", "whatsapp_logs", ["external_message_id"], unique=True)
    op.create_index("ix_whatsapp_logs_received_at", "whatsapp_logs", ["received_at"])

    op.create_table(
        "media_analyses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("original_url", sa.String(length=255), nullable=False),
        sa.Column("processed_url", sa.String(length=255), nullable=False),
        sa.Column("csv_url", sa.String(length=255), nullable=False),
        sa.Column("persons_detected", sa.Integer(), nullable=False),
        sa.Column("faces_blurred", sa.Integer(), nullable=False),
        sa.Column("processing_ms", sa.Integer(), nullable=False),
        sa.Column("summary_json", sa.Text(), nullable=False),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incident_clusters.id", ondelete="SET NULL"), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("media_analyses")
    op.drop_table("whatsapp_logs")
    op.drop_table("action_logs")
    op.drop_table("reports")
    op.drop_table("incident_clusters")
    op.drop_table("relawan")
    op.drop_table("users")
