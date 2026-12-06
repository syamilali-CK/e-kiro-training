import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.declared_heir import DeclaredHeir


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'submitted_awaiting_documents')", name="ck_cases_status"
        ),
        # Drafts have no reference number and no submission time; submissions have both.
        CheckConstraint(
            "(status = 'draft' AND reference_number IS NULL AND submitted_at IS NULL)"
            " OR (status <> 'draft' AND reference_number IS NOT NULL"
            " AND submitted_at IS NOT NULL)",
            name="ck_cases_reference_submitted",
        ),
        Index("ix_cases_applicant_id_created_at", "applicant_id", "created_at"),
        Index("ix_cases_status_submitted_at", "status", "submitted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    applicant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    reference_number: Mapped[str | None] = mapped_column(Text, unique=True)
    deceased_full_name: Mapped[str] = mapped_column(Text, nullable=False)
    deceased_ic_number: Mapped[str] = mapped_column(Text, nullable=False)
    date_of_death: Mapped[date] = mapped_column(Date, nullable=False)
    state_of_residence: Mapped[str] = mapped_column(Text, nullable=False)
    applicant_relationship: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    heirs: Mapped[list[DeclaredHeir]] = relationship(
        order_by=DeclaredHeir.position,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )