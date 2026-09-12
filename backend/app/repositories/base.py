from typing import TypeVar, Generic, Type, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import select, func, update
from app.models.db import BaseModel
from app.models.schemas import PaginatedResponse

ModelType = TypeVar("ModelType", bound=BaseModel)


class BaseRepository(Generic[ModelType]):
    """Generic repository providing standard CRUD operations with soft-delete support."""

    def __init__(self, model: Type[ModelType], db: Session):
        self.model = model
        self.db = db

    def get_by_id(self, id: int, include_deleted: bool = False) -> Optional[ModelType]:
        stmt = select(self.model).where(self.model.id == id)
        if hasattr(self.model, "is_deleted") and not include_deleted:
            stmt = stmt.where(self.model.is_deleted == False)
        return self.db.execute(stmt).scalar_one_or_none()

    def list(
        self,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[ModelType]:
        stmt = select(self.model)
        if hasattr(self.model, "is_deleted") and not include_deleted:
            stmt = stmt.where(self.model.is_deleted == False)
        stmt = stmt.offset(skip).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def paginate(
        self,
        stmt,
        page: int = 1,
        page_size: int = 20,
        item_mapper: Optional[Any] = None
    ) -> PaginatedResponse:
        """Helper to paginate any SQLAlchemy Select statement."""
        page = max(1, page)
        page_size = max(1, min(100, page_size))
        offset = (page - 1) * page_size

        # Count query
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.db.execute(count_stmt).scalar() or 0

        # Data query
        items_stmt = stmt.offset(offset).limit(page_size)
        raw_items = self.db.execute(items_stmt).scalars().all()

        if item_mapper:
            items = [item_mapper(item) for item in raw_items]
        else:
            items = list(raw_items)

        has_next = (offset + len(items)) < total

        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            has_next=has_next
        )

    def create(self, obj_in: Any) -> ModelType:
        if isinstance(obj_in, dict):
            db_obj = self.model(**obj_in)
        else:
            data = obj_in.model_dump() if hasattr(obj_in, "model_dump") else obj_in
            db_obj = self.model(**data)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def update(self, db_obj: ModelType, obj_in: Any) -> ModelType:
        update_data = obj_in.model_dump(exclude_unset=True) if hasattr(obj_in, "model_dump") else obj_in
        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def delete(self, id: int, soft: bool = True) -> bool:
        db_obj = self.get_by_id(id, include_deleted=True)
        if not db_obj:
            return False
        if soft and hasattr(db_obj, "is_deleted"):
            db_obj.is_deleted = True
            self.db.commit()
        else:
            self.db.delete(db_obj)
            self.db.commit()
        return True
