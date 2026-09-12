from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.db import ExtractedData, Document
from app.repositories.base import BaseRepository


class ExtractedDataRepository(BaseRepository[ExtractedData]):
    def __init__(self, db: Session):
        super().__init__(ExtractedData, db)

    def get_by_document(
        self,
        document_id: int,
        data_type: Optional[str] = None
    ) -> list[ExtractedData]:
        stmt = select(ExtractedData).where(
            ExtractedData.document_id == document_id,
            ExtractedData.is_deleted == False
        )
        if data_type:
            stmt = stmt.where(ExtractedData.data_type == data_type)
        stmt = stmt.order_by(ExtractedData.created_at.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_by_encounter(
        self,
        encounter_id: int,
        data_type: Optional[str] = None
    ) -> list[ExtractedData]:
        stmt = (
            select(ExtractedData)
            .join(Document, ExtractedData.document_id == Document.id)
            .where(
                Document.encounter_id == encounter_id,
                Document.is_deleted == False,
                ExtractedData.is_deleted == False
            )
        )
        if data_type:
            stmt = stmt.where(ExtractedData.data_type == data_type)
        stmt = stmt.order_by(ExtractedData.created_at.asc())
        return list(self.db.execute(stmt).scalars().all())
