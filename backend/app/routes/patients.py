from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.patient_service import PatientService
from app.services.encounter_service import EncounterService
from app.services.timeline_service import TimelineService
from app.services.medication_service import MedicationService
from app.models.schemas import (
    PatientCreate, PatientUpdate, PatientResponse,
    PatientRegisterRequest, PatientRegisterResponse,
    EncounterResponse, TimelineEventResponse, MedicationResponse,
    DocumentResponse, MedicalHistoryResponse, PatientHospitalItem,
    PaginatedResponse
)

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("", response_model=PaginatedResponse[PatientResponse])
def list_patients(
    search: Optional[str] = Query(None, description="Fuzzy search on name or MRN"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """List or search patients with pagination."""
    service = PatientService(db)
    return service.search_patients(query=search, page=page, page_size=page_size)


@router.post("/register", response_model=PatientRegisterResponse, status_code=201)
def register_patient(data: PatientRegisterRequest, db: Session = Depends(get_db)):
    """First-time patient registration with auto-generated MRN and initial encounter (UC-10)."""
    service = PatientService(db)
    return service.register_patient(data)


@router.get("/{mrn}", response_model=PatientResponse)
def get_patient(mrn: str, db: Session = Depends(get_db)):
    """Get patient profile by MRN."""
    service = PatientService(db)
    return service.get_by_mrn(mrn)


@router.post("", response_model=PatientResponse, status_code=201)
def create_patient(data: PatientCreate, db: Session = Depends(get_db)):
    """Create a new patient record."""
    service = PatientService(db)
    return service.create_patient(data)


@router.patch("/{mrn}", response_model=PatientResponse)
def update_patient(mrn: str, data: PatientUpdate, db: Session = Depends(get_db)):
    """Update patient demographics."""
    service = PatientService(db)
    return service.update_patient(mrn, data)


@router.get("/{mrn}/encounters", response_model=PaginatedResponse[EncounterResponse])
def get_patient_encounters(
    mrn: str,
    status: Optional[str] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """List all encounters for a patient."""
    service = EncounterService(db)
    return service.get_patient_encounters(mrn, status=status, page=page, page_size=page_size)


@router.get("/{mrn}/timeline", response_model=list[TimelineEventResponse])
def get_patient_timeline(
    mrn: str,
    event_type: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Longitudinal timeline across all encounters."""
    service = TimelineService(db)
    return service.get_by_patient(mrn, event_type=event_type)


@router.get("/{mrn}/medications/current", response_model=list[MedicationResponse])
def get_patient_current_medications(mrn: str, db: Session = Depends(get_db)):
    """Current active medications for patient."""
    service = MedicationService(db)
    return service.get_current_for_patient(mrn)


@router.get("/{mrn}/external-records", response_model=list[DocumentResponse])
def get_patient_external_records(mrn: str, db: Session = Depends(get_db)):
    """Retrieve all external records from other hospitals for this patient (UC-11)."""
    service = PatientService(db)
    return service.get_external_records(mrn)


@router.get("/{mrn}/medical-history", response_model=MedicalHistoryResponse)
def get_patient_medical_history(mrn: str, db: Session = Depends(get_db)):
    """Aggregated baseline medical history from external records and past encounters (UC-11)."""
    service = PatientService(db)
    return service.get_medical_history(mrn)


@router.get("/{mrn}/hospitals", response_model=list[PatientHospitalItem])
def get_patient_hospitals(mrn: str, db: Session = Depends(get_db)):
    """Get all unique hospital sources where this patient has records."""
    service = PatientService(db)
    return service.get_patient_hospitals(mrn)

