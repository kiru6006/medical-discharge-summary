from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.medication_service import MedicationService
from app.models.schemas import MedicationUpdate, MedicationResponse, MedicationDiff

router = APIRouter(tags=["Medications"])


@router.patch("/medications/{id}", response_model=MedicationResponse)
def update_medication(
    id: int,
    data: MedicationUpdate,
    db: Session = Depends(get_db)
):
    """Update medication details or verify dosage."""
    service = MedicationService(db)
    return service.update_medication(id, data)


@router.get("/patients/{mrn}/medications/diff", response_model=MedicationDiff)
def compare_medications(
    mrn: str,
    encounter_current: int = Query(..., description="Current encounter ID"),
    encounter_previous: int = Query(..., description="Previous encounter ID"),
    db: Session = Depends(get_db)
):
    """Deterministic medication comparison between two encounters."""
    service = MedicationService(db)
    return service.compare_encounters(
        mrn=mrn,
        encounter_current_id=encounter_current,
        encounter_previous_id=encounter_previous
    )
