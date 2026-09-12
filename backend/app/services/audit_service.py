from typing import Optional, Any
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from app.repositories.audit_repo import AuditRepository


class AuditService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AuditRepository(db)

    def log(
        self,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: int,
        description: Optional[str] = None,
        before_state: Optional[Any] = None,
        after_state: Optional[Any] = None,
        ip_address: Optional[str] = None,
        extra_metadata: Optional[dict[str, Any]] = None,
    ):
        """Standardized service method for recording audit logs."""
        b_state = jsonable_encoder(before_state) if before_state is not None else None
        a_state = jsonable_encoder(after_state) if after_state is not None else None
        meta = jsonable_encoder(extra_metadata) if extra_metadata is not None else None

        return self.repo.log(
            actor=actor or "Dr. K. S. Sharma",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            before_state=b_state,
            after_state=a_state,
            ip_address=ip_address,
            extra_metadata=meta,
        )
