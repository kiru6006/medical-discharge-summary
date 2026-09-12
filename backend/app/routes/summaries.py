from typing import Optional
from fastapi import APIRouter, Depends, Response, Body, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database import get_db
from app.services.summary_service import SummaryService
from app.models.db import DischargeSummary
from app.models.schemas import (
    GenerateSummaryRequest, GenerateSummaryResponse,
    DischargeSummaryDetailResponse, SummarySectionResponse,
    DischargeSummaryResponse, EvidenceLinkResponse,
    VerifyFlagRequest, VerifyFlagResponse
)

router = APIRouter(tags=["Discharge Summaries"])


@router.post("/encounters/{id}/summary/generate", response_model=GenerateSummaryResponse)
def generate_summary(
    id: int,
    request: GenerateSummaryRequest,
    db: Session = Depends(get_db)
):
    """Run LangGraph AI pipeline to draft discharge summary."""
    service = SummaryService(db)
    request.encounter_id = id
    return service.generate_summary(request)


@router.post("/encounters/{id}/consultation-summary/generate", response_model=GenerateSummaryResponse)
def generate_consultation_summary(
    id: int,
    request: GenerateSummaryRequest,
    db: Session = Depends(get_db)
):
    """Run AI synthesis to draft 10-section outpatient consultation summary."""
    service = SummaryService(db)
    request.encounter_id = id
    return service.generate_consultation_summary(request)


@router.get("/summaries/{id}", response_model=DischargeSummaryDetailResponse)
def get_summary(id: int, db: Session = Depends(get_db)):
    """Retrieve full discharge summary with sections and evidence links."""
    service = SummaryService(db)
    return service.get_summary(id)


@router.get("/summaries/{id}/sections", response_model=list[SummarySectionResponse])
def get_summary_sections(id: int, db: Session = Depends(get_db)):
    """Get all sections of a discharge summary."""
    service = SummaryService(db)
    summary = service.get_summary(id)
    return summary.sections


@router.patch("/summaries/{id}/sections/{section_key}", response_model=SummarySectionResponse)
def update_section(
    id: int,
    section_key: str,
    payload: dict = Body(...),
    db: Session = Depends(get_db)
):
    """Update section content and audit diff."""
    service = SummaryService(db)
    content = payload.get("content", "")
    return service.update_section(id, section_key, content)


@router.post("/summaries/{id}/sections/{section_key}/verify-flag", response_model=VerifyFlagResponse)
def verify_flag(
    id: int,
    section_key: str,
    payload: VerifyFlagRequest,
    db: Session = Depends(get_db)
):
    """Resolve a specific [VERIFY] flag in a section, recalculating priority and audit log."""
    service = SummaryService(db)
    return service.verify_flag(
        summary_id=id,
        section_key=section_key,
        flag_text=payload.flag_text,
        resolution_note=payload.resolution_note
    )



@router.post("/summaries/{id}/approve", response_model=DischargeSummaryDetailResponse)
def approve_summary(
    id: int,
    payload: dict = Body(default={}),
    db: Session = Depends(get_db)
):
    """Approve discharge summary (validates no unresolved [VERIFY] tags)."""
    service = SummaryService(db)
    approved_by = payload.get("approved_by", "Dr. K. S. Sharma")
    return service.approve_summary(id, approved_by=approved_by)


@router.post("/summaries/{id}/reject", response_model=DischargeSummaryResponse)
def reject_summary(
    id: int,
    payload: dict = Body(default={}),
    db: Session = Depends(get_db)
):
    """Reject summary and return to draft."""
    stmt = select(DischargeSummary).where(DischargeSummary.id == id)
    summary = db.execute(stmt).scalar_one_or_none()
    if summary:
        summary.status = "draft"
        db.commit()
        db.refresh(summary)
    return DischargeSummaryResponse.model_validate(summary)


@router.get("/summaries/{id}/export/pdf")
def export_pdf(id: int, db: Session = Depends(get_db)):
    """Export formatted clinical PDF discharge summary."""
    service = SummaryService(db)
    pdf_bytes = service.export_pdf(id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="discharge_summary_{id}.pdf"'
        }
    )


@router.get("/summaries/{id}/versions", response_model=list[DischargeSummaryResponse])
def get_summary_versions(id: int, db: Session = Depends(get_db)):
    """Get all versions of summary for encounter."""
    stmt = select(DischargeSummary).where(DischargeSummary.id == id)
    summary = db.execute(stmt).scalar_one_or_none()
    if not summary:
        return []
    enc_id = summary.encounter_id
    versions_stmt = select(DischargeSummary).where(DischargeSummary.encounter_id == enc_id).order_by(DischargeSummary.version.desc())
    versions = list(db.execute(versions_stmt).scalars().all())
    return [DischargeSummaryResponse.model_validate(v) for v in versions]
