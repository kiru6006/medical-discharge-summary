from typing import Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.models.db import AuditLog
from app.models.schemas import PaginatedResponse, AuditLogResponse


class AuditRepository:
    """Repository for immutable AuditLog entries."""

    def __init__(self, db: Session):
        self.db = db

    def log(
        self,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: int,
        description: Optional[str] = None,
        before_state: Optional[dict[str, Any]] = None,
        after_state: Optional[dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        extra_metadata: Optional[dict[str, Any]] = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            before_state=before_state,
            after_state=after_state,
            ip_address=ip_address,
            extra_metadata=extra_metadata,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def list_logs(
        self,
        actor: Optional[str] = None,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> PaginatedResponse[AuditLogResponse]:
        stmt = select(AuditLog)

        if actor:
            stmt = stmt.where(AuditLog.actor == actor)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if entity_type:
            stmt = stmt.where(AuditLog.entity_type == entity_type)
        if entity_id:
            stmt = stmt.where(AuditLog.entity_id == entity_id)
        if from_date:
            stmt = stmt.where(AuditLog.created_at >= from_date)
        if to_date:
            stmt = stmt.where(AuditLog.created_at <= to_date)

        stmt = stmt.order_by(AuditLog.created_at.desc())

        # Count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.db.execute(count_stmt).scalar() or 0

        # Data
        offset = (page - 1) * page_size
        items_stmt = stmt.offset(offset).limit(page_size)
        items = list(self.db.execute(items_stmt).scalars().all())

        return PaginatedResponse(
            items=[AuditLogResponse.model_validate(i) for i in items],
            total=total,
            page=page,
            page_size=page_size,
            has_next=(offset + len(items)) < total,
        )

    def get_by_entity(self, entity_type: str, entity_id: int) -> list[AuditLogResponse]:
        stmt = (
            select(AuditLog)
            .where(
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id
            )
            .order_by(AuditLog.created_at.desc())
        )
        items = list(self.db.execute(stmt).scalars().all())
        return [AuditLogResponse.model_validate(i) for i in items]

    def get_summary(
        self,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> dict[str, Any]:
        stmt = select(AuditLog)
        if from_date:
            stmt = stmt.where(AuditLog.created_at >= from_date)
        if to_date:
            stmt = stmt.where(AuditLog.created_at <= to_date)

        logs = list(self.db.execute(stmt).scalars().all())

        by_action: dict[str, int] = {}
        by_actor: dict[str, int] = {}
        ai_gens = [l for l in logs if l.action == "generate" and l.entity_type == "discharge_summary"]

        for log in logs:
            by_action[log.action] = by_action.get(log.action, 0) + 1
            by_actor[log.actor] = by_actor.get(log.actor, 0) + 1

        avg_time = 0.0
        if ai_gens:
            times = [l.extra_metadata.get("generation_time", 0.0) for l in ai_gens if l.extra_metadata]
            avg_time = sum(times) / len(times) if times else 0.0

        return {
            "total_actions": len(logs),
            "by_action": by_action,
            "by_actor": by_actor,
            "ai_generations": {
                "total": len(ai_gens),
                "avg_time_seconds": round(avg_time, 2)
            }
        }
