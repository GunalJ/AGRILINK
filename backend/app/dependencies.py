"""Common FastAPI query dependencies (pagination, audit logging)."""

from typing import Optional

from fastapi import Query
from sqlalchemy.orm import Session

from backend.app.models import AuditLog


class PaginationParams:
    """Reusable pagination parameters."""

    def __init__(
        self,
        skip: int = Query(0, ge=0, description="Number of records to skip"),
        limit: int = Query(50, ge=1, le=500, description="Maximum records to return"),
    ) -> None:
        self.skip = skip
        self.limit = limit


def record_audit(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: str,
    user_id: Optional[int] = None,
    details: Optional[dict] = None,
) -> None:
    """Persist an audit log entry."""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details=details or {},
    )
    db.add(entry)
    db.commit()
