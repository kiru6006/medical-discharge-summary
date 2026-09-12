from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.encounter_service import EncounterService
from app.services.document_service import DocumentService
from app.services.medication_service import MedicationService
from app.services.timeline_service import TimelineService
from app.services.examination_service import ExaminationService
from app.repositories.extracted_data_repo import ExtractedDataRepository
from app.services.summary_service import SummaryService
from app.models.schemas import (
    EncounterCreate, EncounterUpdate, EncounterResponse, EncounterDetailResponse,
    DocumentResponse, MedicationResponse, TimelineEventResponse, ExtractedDataResponse,
    ExaminationFindingsCreate, ExaminationFindingsResponse,
    PipelineStatusResponse, LabSummaryResponse,
    CategoryCompletenessResponse
)

router = APIRouter(prefix="/encounters", tags=["Encounters"])


@router.get("/{id}", response_model=EncounterDetailResponse)
def get_encounter(id: int, db: Session = Depends(get_db)):
    """Get encounter details with aggregated counts."""
    service = EncounterService(db)
    return service.get_by_id(id)


@router.post("", response_model=EncounterResponse, status_code=201)
def create_encounter(data: EncounterCreate, db: Session = Depends(get_db)):
    """Create a new admission encounter."""
    service = EncounterService(db)
    return service.create_encounter(data)


@router.patch("/{id}", response_model=EncounterResponse)
def update_encounter(id: int, data: EncounterUpdate, db: Session = Depends(get_db)):
    """Update encounter details or discharge date/status."""
    service = EncounterService(db)
    return service.update_encounter(id, data)


@router.get("/{id}/documents", response_model=list[DocumentResponse])
def get_encounter_documents(id: int, db: Session = Depends(get_db)):
    """Get all documents uploaded for this encounter."""
    service = DocumentService(db)
    docs = service.repo.get_by_encounter(id)
    return [DocumentResponse.model_validate(d) for d in docs]


@router.get("/{id}/medications", response_model=list[MedicationResponse])
def get_encounter_medications(
    id: int,
    status: Optional[str] = Query(None, description="new | continued | modified | stopped"),
    db: Session = Depends(get_db)
):
    """Get all medications for this encounter."""
    service = MedicationService(db)
    return service.get_by_encounter(id, status=status)


@router.get("/{id}/timeline", response_model=list[TimelineEventResponse])
def get_encounter_timeline(id: int, db: Session = Depends(get_db)):
    """Get chronological timeline of events for this encounter."""
    service = TimelineService(db)
    return service.get_by_encounter(id)


@router.get("/{id}/extracted-data", response_model=list[ExtractedDataResponse])
def get_encounter_extracted_data(
    id: int,
    data_type: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get all extracted clinical items for this encounter."""
    repo = ExtractedDataRepository(db)
    records = repo.get_by_encounter(id, data_type=data_type)
    return [ExtractedDataResponse.model_validate(r) for r in records]


@router.get("/{id}/examination", response_model=Optional[ExaminationFindingsResponse])
def get_examination_findings(id: int, db: Session = Depends(get_db)):
    """Get physical examination findings for encounter."""
    service = ExaminationService(db)
    return service.get_examination_findings(id)


@router.post("/{id}/examination", response_model=ExaminationFindingsResponse, status_code=200)
def save_examination_findings(
    id: int,
    data: ExaminationFindingsCreate,
    db: Session = Depends(get_db)
):
    """Create or update physical examination findings for encounter."""
    service = ExaminationService(db)
    return service.save_examination_findings(encounter_id=id, data=data)


@router.get("/{id}/pipeline-status", response_model=PipelineStatusResponse)
def get_pipeline_status(id: int, db: Session = Depends(get_db)):
    """Get extraction health, document statuses, and summary generation blocker state."""
    service = DocumentService(db)
    return service.get_pipeline_status(id)


@router.get("/{id}/lab-summary", response_model=LabSummaryResponse)
def get_lab_summary(id: int, db: Session = Depends(get_db)):
    """Get structured lab results grouped by category with reference ranges and abnormality flags."""
    service = SummaryService(db)
    return service.get_lab_summary(id)


@router.get("/{id}/category-completeness", response_model=CategoryCompletenessResponse)
def get_category_completeness(id: int, db: Session = Depends(get_db)):
    """Get card-by-card category completeness and hospital source provenance."""
    service = SummaryService(db)
    return service.get_category_completeness(id)



