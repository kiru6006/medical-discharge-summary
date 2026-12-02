"""
Clinical Document Intelligence Service Facade.
Composes ingestion/parsing, clinical fact querying, and Layer-4 physician review & export mixins.
"""

from sqlalchemy.orm import Session

from app.services.audit_service import AuditService
from app.clinical_intelligence.ingestion_service import IngestionServiceMixin, _utcnow
from app.clinical_intelligence.query_service import ClinicalQueryServiceMixin
from app.clinical_intelligence.review_export_service import ReviewExportServiceMixin

__all__ = ["ClinicalIntelligenceService", "_utcnow"]


class ClinicalIntelligenceService(
    IngestionServiceMixin,
    ClinicalQueryServiceMixin,
    ReviewExportServiceMixin,
):
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditService(db)
