"""Import every model so Base.metadata knows all tables (Alembic reads it)."""

from app.models.case import Case
from app.models.declared_heir import DeclaredHeir
from app.models.document import Document
from app.models.document_flag import DocumentFlag
from app.models.extracted_field import ExtractedField
from app.models.reference_counter import ReferenceCounter
from app.models.user import User
from app.models.user_session import UserSession

__all__ = [
    "Case",
    "DeclaredHeir",
    "Document",
    "DocumentFlag",
    "ExtractedField",
    "ReferenceCounter",
    "User",
    "UserSession",
]
