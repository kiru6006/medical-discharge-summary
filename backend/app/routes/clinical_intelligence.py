"""REST API endpoints for Clinical Document Intelligence, Physician Review & Report Exports."""

from datetime import datetime
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.clinical_intelligence.constants import (
    PROFESSIONAL_ROLES,
    MEDICAL_SPECIALTIES,
    MASTER_CATEGORIES,
    ProcessingStatus,
    ErrorOrigin,
)
from app.clinical_intelligence.schemas import (
    ClinicalDocumentResponse,
    ClinicalFactResponse,
    DocumentPageResponse,
    CategorySummaryTile,
    DailyRecordGroup,
    PhysicianReviewCreate,
    PhysicianReviewResponse,
    BulkReviewRequest,
    BulkReviewResponse,
    GenerateClinicalSummaryRequest,
    ClinicalReportSummaryResponse,
    ResolveQuarantineRequest,
    RetryStageRequest,
    ExportReportResponse,
)
from app.clinical_intelligence.service import ClinicalIntelligenceService

router = APIRouter(tags=["Clinical Document Intelligence"])


@router.get("/clinical-config/metadata")
def get_clinical_metadata():
    """Return configurable healthcare roles, specialties, A-W categories, responsibility matrix, and error origins."""
    return {
        "professional_roles": PROFESSIONAL_ROLES,
        "medical_specialties": MEDICAL_SPECIALTIES,
        "master_categories": list(MASTER_CATEGORIES.values()),
        "processing_statuses": [s.value for s in ProcessingStatus],
        "error_origins": [e.value for e in ErrorOrigin],
    }


@router.post(
    "/encounters/{encounter_id}/clinical-documents/upload",
    response_model=ClinicalDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_clinical_document(
    encounter_id: int,
    file: UploadFile = File(...),
    document_type: Optional[str] = Form(None),
    clinical_department: Optional[str] = Form(None),
    author_name: Optional[str] = Form(None),
    professional_role: Optional[str] = Form(None),
    document_date: Optional[str] = Form(None),
    clinical_event_date: Optional[str] = Form(None),
    uploading_user: str = Form("Dr. K. S. Sharma"),
    auto_process: bool = Form(True),
    db: Session = Depends(get_db),
):
    """Upload clinical document (PDF, DOCX, XLSX, CSV, TXT, RTF, HTML, JSON, JPEG, PNG, TIFF) and run pipeline."""
    def _parse_d(val: Optional[str]):
        if not val:
            return None
        try:
            return datetime.strptime(val, "%Y-%m-%d").date()
        except ValueError:
            return None

    svc = ClinicalIntelligenceService(db)
    return svc.upload_and_process(
        encounter_id=encounter_id,
        file=file,
        document_type=document_type,
        clinical_department=clinical_department,
        author_name=author_name,
        professional_role=professional_role,
        document_date=_parse_d(document_date),
        clinical_event_date=_parse_d(clinical_event_date),
        uploading_user=uploading_user,
        auto_process=auto_process,
    )


@router.get("/encounters/{encounter_id}/clinical-documents", response_model=list[ClinicalDocumentResponse])
def list_clinical_documents(encounter_id: int, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).list_encounter_documents(encounter_id)


@router.get("/clinical-documents/{doc_id}/status", response_model=ClinicalDocumentResponse)
def get_clinical_document_status(doc_id: int, db: Session = Depends(get_db)):
    svc = ClinicalIntelligenceService(db)
    doc = svc._get_document_or_404(doc_id)
    return svc._to_doc_response(doc)


@router.post("/clinical-documents/{doc_id}/process", response_model=ClinicalDocumentResponse)
def trigger_document_processing(doc_id: int, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).process_document(doc_id)


@router.post("/clinical-documents/{doc_id}/retry-stage", response_model=ClinicalDocumentResponse)
def retry_document_stage(doc_id: int, req: RetryStageRequest, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).retry_stage(doc_id, req.stage)


@router.post("/clinical-documents/{doc_id}/resolve-quarantine", response_model=ClinicalDocumentResponse)
def resolve_quarantined_document(doc_id: int, req: ResolveQuarantineRequest, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).resolve_quarantine(doc_id, req)


@router.get("/clinical-documents/{doc_id}/pages", response_model=list[DocumentPageResponse])
def get_clinical_document_pages(doc_id: int, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).get_document_pages(doc_id)


@router.get("/clinical-documents/{doc_id}/file")
def download_original_clinical_document(doc_id: int, db: Session = Depends(get_db)):
    """Serve original immutable source document for side-by-side Physician Evidence Viewer."""
    svc = ClinicalIntelligenceService(db)
    doc = svc._get_document_or_404(doc_id)
    full_path = settings.ROOT_DIR / doc.file_path
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Source document file not found on disk")
    return FileResponse(path=str(full_path), filename=doc.file_name)


@router.get("/encounters/{encounter_id}/clinical-facts", response_model=list[ClinicalFactResponse])
def list_clinical_facts(
    encounter_id: int,
    category: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    event_status: Optional[str] = Query(None),
    only_conflicts: bool = Query(False),
    only_uncertain: bool = Query(False),
    document_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    return ClinicalIntelligenceService(db).list_clinical_facts(
        encounter_id=encounter_id,
        category=category,
        role=role,
        department=department,
        review_status=review_status,
        event_status=event_status,
        only_conflicts=only_conflicts,
        only_uncertain=only_uncertain,
        document_id=document_id,
    )


@router.get("/encounters/{encounter_id}/clinical-categories", response_model=list[CategorySummaryTile])
def get_clinical_categories(encounter_id: int, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).get_category_overview(encounter_id)


@router.get("/encounters/{encounter_id}/daily-records", response_model=list[DailyRecordGroup])
def get_daily_clinical_records(
    encounter_id: int,
    role: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return ClinicalIntelligenceService(db).get_daily_records(
        encounter_id=encounter_id,
        role=role,
        department=department,
        category=category,
        review_status=review_status,
    )


@router.post("/encounters/{encounter_id}/clinical-summaries/generate", response_model=ClinicalReportSummaryResponse)
def generate_clinical_summary(
    encounter_id: int,
    req: GenerateClinicalSummaryRequest,
    db: Session = Depends(get_db),
):
    return ClinicalIntelligenceService(db).generate_clinical_summary(encounter_id, req)


@router.get("/encounters/{encounter_id}/clinical-summaries", response_model=list[ClinicalReportSummaryResponse])
def list_clinical_summaries(encounter_id: int, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).list_clinical_summaries(encounter_id)


@router.post("/reviews", response_model=PhysicianReviewResponse, status_code=status.HTTP_201_CREATED)
def submit_physician_review(req: PhysicianReviewCreate, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).submit_physician_review(req)


@router.post("/reviews/bulk", response_model=BulkReviewResponse)
def bulk_review_facts(req: BulkReviewRequest, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).bulk_review_facts(req)


@router.get("/encounters/{encounter_id}/reviews", response_model=list[PhysicianReviewResponse])
def list_encounter_reviews(encounter_id: int, db: Session = Depends(get_db)):
    return ClinicalIntelligenceService(db).list_reviews(encounter_id)


@router.get("/encounters/{encounter_id}/reports/export", response_model=ExportReportResponse)
def export_clinical_report(
    encounter_id: int,
    report_type: str = Query("complete_encounter"),
    db: Session = Depends(get_db),
):
    return ClinicalIntelligenceService(db).export_report(encounter_id, report_type=report_type)
