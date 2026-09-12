from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.document_service import DocumentService
from app.models.schemas import (
    DocumentResponse,
    DocumentDetailResponse,
    DocumentUploadResponse,
    DocumentDiagnosticResponse,
    AcceptExtractionRequest,
    AcceptExtractionResponse,
    SetHospitalRequest,
    ExtractedDataResponse,
)

router = APIRouter(tags=["Documents"])


@router.post("/encounters/{id}/documents/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    id: int,
    file: UploadFile = File(...),
    document_type: Optional[str] = Form(None),
    source_hospital: Optional[str] = Form(None),
    document_date: Optional[str] = Form(None),
    is_external: bool = Form(False),
    db: Session = Depends(get_db)
):
    """Upload a medical document (PDF, JPEG, PNG) and run text extraction."""
    from datetime import datetime
    parsed_date = None
    if document_date:
        try:
            parsed_date = datetime.strptime(document_date, "%Y-%m-%d").date()
        except ValueError:
            pass

    service = DocumentService(db)
    return service.upload_document(
        encounter_id=id,
        file=file,
        document_type=document_type,
        source_hospital=source_hospital,
        document_date=parsed_date,
        is_external=is_external
    )


@router.post("/encounters/{id}/documents/upload-batch", response_model=list[DocumentUploadResponse], status_code=status.HTTP_201_CREATED)
def upload_batch_documents(
    id: int,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    """Upload multiple documents sequentially."""
    service = DocumentService(db)
    results = []
    for file in files:
        doc = service.upload_document(encounter_id=id, file=file)
        results.append(doc)
    return results


@router.get("/documents/{id}", response_model=DocumentDetailResponse)
def get_document(id: int, db: Session = Depends(get_db)):
    """Get document details with raw text snippet."""
    service = DocumentService(db)
    return service.get_document(id)


@router.get("/documents/{id}/text")
def get_document_text(id: int, db: Session = Depends(get_db)):
    """Get full extracted text and OCR metrics for a document."""
    service = DocumentService(db)
    return service.get_document_text(id)


@router.get("/documents/{id}/diagnostic", response_model=DocumentDiagnosticResponse)
def get_document_diagnostic(id: int, db: Session = Depends(get_db)):
    """Get extraction and pipeline diagnostics for a document."""
    service = DocumentService(db)
    return service.get_document_diagnostic(id)


@router.post("/documents/{id}/re-extract", response_model=DocumentUploadResponse)
def re_extract_document(id: int, db: Session = Depends(get_db)):
    """Re-run extraction pipeline for a document."""
    service = DocumentService(db)
    return service.re_extract_document(id)


@router.post("/documents/{id}/accept-extraction", response_model=AcceptExtractionResponse)
def accept_document_extraction(
    id: int,
    request: AcceptExtractionRequest,
    db: Session = Depends(get_db)
):
    """Doctor confirmation gate: accept, modify, or reject extracted clinical facts."""
    service = DocumentService(db)
    return service.accept_extraction(id, request)


@router.post("/documents/{id}/set-hospital", response_model=DocumentResponse)
def set_document_hospital(
    id: int,
    request: SetHospitalRequest,
    db: Session = Depends(get_db)
):
    """Set or override hospital source for an uploaded document."""
    service = DocumentService(db)
    return service.set_hospital(id, request)


@router.get("/documents/{id}/extracted-data", response_model=list[ExtractedDataResponse])
def get_document_extracted_data(id: int, db: Session = Depends(get_db)):
    """Get extracted clinical items with category mappings and acceptance status."""
    service = DocumentService(db)
    return service.get_extracted_data(id)


@router.delete("/documents/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(id: int, db: Session = Depends(get_db)):
    """Soft-delete an uploaded document."""
    service = DocumentService(db)
    service.delete_document(id)
    return None


