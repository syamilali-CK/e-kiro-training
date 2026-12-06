"""users, sessions, cases, declared_heirs, reference_counters

Revision ID: 0001_users_sessions_cases
Revises:
Create Date: 2026-06-12
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_users_sessions_cases"
down_revision = None
branch_labels = None
depends_on = None

_UUID_DEFAULT = sa.text("gen_random_uuid()")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("failed_login_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint(
            "role IN ('applicant', 'officer', 'administrator')", name="ck_users_role"
        ),
    )

    op.create_table(
        "sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_sessions"),
        sa.UniqueConstraint("token_hash", name="uq_sessions_token_hash"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_sessions_user_id_users", ondelete="CASCADE"
        ),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_expires_at", "sessions", ["expires_at"])

    op.create_table(
        "cases",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("applicant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("reference_number", sa.Text(), nullable=True),
        sa.Column("deceased_full_name", sa.Text(), nullable=False),
        sa.Column("deceased_ic_number", sa.Text(), nullable=False),
        sa.Column("date_of_death", sa.Date(), nullable=False),
        sa.Column("state_of_residence", sa.Text(), nullable=False),
        sa.Column("applicant_relationship", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_cases"),
        sa.UniqueConstraint("reference_number", name="uq_cases_reference_number"),
        sa.ForeignKeyConstraint(["applicant_id"], ["users.id"], name="fk_cases_applicant_id_users"),
        sa.CheckConstraint(
            "status IN ('draft', 'submitted_awaiting_documents')", name="ck_cases_status"
        ),
        sa.CheckConstraint(
            "(status = 'draft' AND reference_number IS NULL AND submitted_at IS NULL)"
            " OR (status <> 'draft' AND reference_number IS NOT NULL"
            " AND submitted_at IS NOT NULL)",
            name="ck_cases_reference_submitted",
        ),
    )
    op.create_index("ix_cases_applicant_id_created_at", "cases", ["applicant_id", "created_at"])
    op.create_index("ix_cases_status_submitted_at", "cases", ["status", "submitted_at"])

    op.create_table(
        "declared_heirs",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("relationship", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_declared_heirs"),
        sa.UniqueConstraint("case_id", "position", name="uq_declared_heirs_case_id_position"),
        sa.ForeignKeyConstraint(
            ["case_id"], ["cases.id"], name="fk_declared_heirs_case_id_cases", ondelete="CASCADE"
        ),
    )

    op.create_table(
        "reference_counters",
        sa.Column("year", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("last_value", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("year", name="pk_reference_counters"),
    )


def downgrade() -> None:
    op.drop_table("reference_counters")
    op.drop_table("declared_heirs")
    op.drop_index("ix_cases_status_submitted_at", table_name="cases")
    op.drop_index("ix_cases_applicant_id_created_at", table_name="cases")
    op.drop_table("cases")
    op.drop_index("ix_sessions_expires_at", table_name="sessions")
    op.drop_index("ix_sessions_user_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("users")
