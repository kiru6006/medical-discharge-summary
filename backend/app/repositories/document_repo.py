from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.db import Document
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, db: Session):
        super().__init__(Document, db)

    def get_by_encounter(self, encounter_id: int) -> list[Document]:
        stmt = (
            select(Document)
            .where(
                Document.encounter_id == encounter_id,
                Document.is_deleted == False
            )
            .order_by(Document.created_at.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def update_extraction_status(
        self,
        document_id: int,
        status: str,
        raw_text: Optional[str] = None,
        page_count: Optional[int] = None,
        ocr_confidence: Optional[float] = None,
        document_type: Optional[str] = None,
        error: Optional[str] = None,
        structured_tables: Optional[list] = None,
        extraction_method: Optional[str] = None,
        extracted_char_count: Optional[int] = None,
        extraction_attempts: Optional[list] = None,
        source_hospital: Optional[str] = None,
        source_hospital_name: Optional[str] = None,
        source_hospital_city: Optional[str] = None,
        source_hospital_type: Optional[str] = None,
        hospital_detection_method: Optional[str] = None,
        hospital_detection_confidence: Optional[float] = None,
        is_external: Optional[bool] = None,
    ) -> Optional[Document]:
        doc = self.get_by_id(document_id)
        if not doc:
            return None

        doc.extraction_status = status
        if raw_text is not None:
            doc.raw_text = raw_text
        if page_count is not None:
            doc.page_count = page_count
        if ocr_confidence is not None:
            doc.ocr_confidence = ocr_confidence
        if document_type is not None:
            doc.document_type = document_type
        if error is not None:
            doc.extraction_error = error
        if structured_tables is not None:
            doc.structured_tables = structured_tables
        if extraction_method is not None:
            doc.extraction_method = extraction_method
        if extracted_char_count is not None:
            doc.extracted_char_count = extracted_char_count
        if extraction_attempts is not None:
            doc.extraction_attempts = extraction_attempts
        if source_hospital is not None:
            doc.source_hospital = source_hospital
        if source_hospital_name is not None:
            doc.source_hospital_name = source_hospital_name
        if source_hospital_city is not None:
            doc.source_hospital_city = source_hospital_city
        if source_hospital_type is not None:
            doc.source_hospital_type = source_hospital_type
        if hospital_detection_method is not None:
            doc.hospital_detection_method = hospital_detection_method
        if hospital_detection_confidence is not None:
            doc.hospital_detection_confidence = hospital_detection_confidence
        if is_external is not None:
            doc.is_external = is_external

        self.db.commit()
        self.db.refresh(doc)
        return doc

    def update_hospital_metadata(
        self,
        document_id: int,
        hospital_name: str,
        hospital_city: Optional[str] = None,
        hospital_type: Optional[str] = "corporate_chain",
        is_external: bool = True,
        detection_method: str = "doctor_override",
        confidence: float = 1.0,
    ) -> Optional[Document]:
        doc = self.get_by_id(document_id)
        if not doc:
            return None

        doc.source_hospital = hospital_name
        doc.source_hospital_name = hospital_name
        doc.source_hospital_city = hospital_city
        doc.source_hospital_type = hospital_type
        doc.is_external = is_external
        doc.hospital_detection_method = detection_method
        doc.hospital_detection_confidence = confidence

        self.db.commit()
        self.db.refresh(doc)
        return doc
