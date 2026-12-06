"""documents, extracted_fields, document_flags

Revision ID: 0002_documents_and_fields
Revises: 0001_users_sessions_cases
Create Date: 2026-06-20
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_documents_and_fields"
down_revision = "0001_users_sessions_cases"
branch_labels = None
depends_on = None

_UUID_DEFAULT = sa.text("gen_random_uuid()")


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_type", sa.Text(), nullable=False),
        sa.Column("file_name", sa.Text(), nullable=False),
        sa.Column("content_type", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.Text(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_documents"),
        sa.UniqueConstraint("storage_key", name="uq_documents_storage_key"),
        sa.ForeignKeyConstraint(
            ["case_id"], ["cases.id"], name="fk_documents_case_id_cases", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"], ["users.id"], name="fk_documents_uploaded_by_users"
        ),
        sa.CheckConstraint(
            "document_type IN ('death_certificate', 'ic_copy', 'other')",
            name="ck_documents_document_type",
        ),
        sa.CheckConstraint(
            "size_bytes BETWEEN 1 AND 5242880", name="ck_documents_size_bytes"
        ),
    )
    op.create_index("ix_documents_case_id_uploaded_at", "documents", ["case_id", "uploaded_at"])

    op.create_table(
        "extracted_fields",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("field_name", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("source_text", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_extracted_fields"),
        sa.UniqueConstraint(
            "document_id", "position", name="uq_extracted_fields_document_id_position"
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            name="fk_extracted_fields_document_id_documents",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "confidence IN ('high', 'medium', 'low')", name="ck_extracted_fields_confidence"
        ),
    )

    op.create_table(
        "document_flags",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=_UUID_DEFAULT, nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("field_name", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_document_flags"),
        sa.UniqueConstraint(
            "document_id", "position", name="uq_document_flags_document_id_position"
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            name="fk_document_flags_document_id_documents",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "code IN ('missing', 'uncertain', 'mismatch')", name="ck_document_flags_code"
        ),
    )


def downgrade() -> None:
    op.drop_table("document_flags")
    op.drop_table("extracted_fields")
    op.drop_index("ix_documents_case_id_uploaded_at", table_name="documents")
    op.drop_table("documents")
