import os
from pathlib import Path
from datetime import date
from typing import Optional
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
import fitz  # PyMuPDF
from PIL import Image
try:
    import pytesseract
except ImportError:
    pytesseract = None

from app.config import settings
from app.repositories.document_repo import DocumentRepository
from app.repositories.encounter_repo import EncounterRepository
from app.models.schemas import DocumentResponse, DocumentDetailResponse
from app.services.audit_service import AuditService

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB


class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DocumentRepository(db)
        self.encounter_repo = EncounterRepository(db)
        self.audit = AuditService(db)

    def upload_document(
        self,
        encounter_id: int,
        file: UploadFile,
        document_type: Optional[str] = None,
        source_hospital: Optional[str] = None,
        document_date: Optional[date] = None,
        is_external: bool = False,
        actor: str = "Dr. K. S. Sharma"
    ) -> DocumentResponse:
        encounter = self.encounter_repo.get_by_id(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter {encounter_id} not found")

        mrn = encounter.patient.mrn if encounter.patient else "UNKNOWN"
        filename = file.filename or "uploaded_document"
        ext = os.path.splitext(filename)[1].lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Allowed types: PDF, JPEG, PNG"
            )

        # Target storage path: data/documents/{mrn}/{encounter_id}/{filename}
        storage_dir = Path(settings.DOCUMENTS_STORAGE_PATH) / mrn / str(encounter_id)
        storage_dir.mkdir(parents=True, exist_ok=True)
        file_path = storage_dir / filename

        # Read content and enforce 20MB limit
        content = file.file.read()
        file_size = len(content)
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of 20MB (received {file_size / (1024*1024):.2f}MB)"
            )

        # Save to disk
        with open(file_path, "wb") as f:
            f.write(content)

        # File type normalization
        file_type = "pdf" if ext == ".pdf" else "jpeg" if ext in {".jpg", ".jpeg"} else "png"

        # Create initial Document record in DB
        doc_record = self.repo.create({
            "encounter_id": encounter_id,
            "file_name": filename,
            "file_path": str(file_path.relative_to(settings.ROOT_DIR)),
            "file_type": file_type,
            "file_size_bytes": file_size,
            "document_type": document_type,
            "source_hospital": source_hospital,
            "document_date": document_date,
            "is_external": is_external,
            "extraction_status": "processing",
        })

        # Synchronous text extraction
        raw_text, page_count, ocr_confidence, error = self._extract_text(file_path, file_type)

        status = "completed"
        if error:
            status = "failed"
        elif ocr_confidence is not None and ocr_confidence < 0.6:
            status = "low_quality"

        updated_doc = self.repo.update_extraction_status(
            document_id=doc_record.id,
            status=status,
            raw_text=raw_text,
            page_count=page_count,
            ocr_confidence=ocr_confidence,
            document_type=document_type,
            error=error
        )

        # Audit log
        self.audit.log(
            actor=actor,
            action="upload",
            entity_type="document",
            entity_id=updated_doc.id,
            description=f"Uploaded {'external ' if is_external else ''}document '{filename}' from '{source_hospital or 'Current Clinic'}' for encounter {encounter_id} ({status})",
            extra_metadata={
                "file_size_bytes": file_size,
                "page_count": page_count,
                "ocr_confidence": ocr_confidence,
                "is_external": is_external,
                "source_hospital": source_hospital,
            }
        )

        return DocumentResponse.model_validate(updated_doc)

    def _extract_text(self, file_path: Path, file_type: str) -> tuple[Optional[str], Optional[int], Optional[float], Optional[str]]:
        """Extract text using PyMuPDF for PDFs or Pillow+pytesseract for images."""
        try:
            if file_type == "pdf":
                doc = fitz.open(file_path)
                page_count = len(doc)
                pages_text = []
                for page_idx in range(page_count):
                    page = doc[page_idx]
                    text = page.get_text("text").strip()
                    pages_text.append(f"--- PAGE {page_idx + 1} ---\n{text}")
                doc.close()

                full_text = "\n\n".join(pages_text).strip()
                if full_text and len(full_text) > 20:
                    return full_text, page_count, 1.0, None
                else:
                    return full_text or "[Scanned PDF with low text density]", page_count, 0.7, None

            elif file_type in {"jpeg", "png"}:
                img = Image.open(file_path)
                extracted_text = ""
                ocr_confidence = 0.85

                if pytesseract:
                    try:
                        extracted_text = pytesseract.image_to_string(img)
                        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
                        confidences = [int(c) for c in data.get("conf", []) if int(c) > 0]
                        if confidences:
                            ocr_confidence = round(sum(confidences) / (len(confidences) * 100), 2)
                    except Exception as ocr_err:
                        extracted_text = f"[OCR Extraction attempted: {str(ocr_err)}]"
                        ocr_confidence = 0.5
                else:
                    extracted_text = "[Tesseract OCR engine not installed locally. Mock OCR text generated]"

                return extracted_text.strip(), 1, ocr_confidence, None

        except Exception as e:
            return None, None, None, f"Text extraction failed: {str(e)}"

        return None, None, None, "Unknown format"

    def get_document(self, document_id: int) -> DocumentDetailResponse:
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
        return DocumentDetailResponse(
            id=doc.id,
            encounter_id=doc.encounter_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_type=doc.file_type,
            file_size_bytes=doc.file_size_bytes,
            page_count=doc.page_count,
            document_type=doc.document_type,
            source_hospital=doc.source_hospital,
            document_date=doc.document_date,
            is_external=doc.is_external,
            ocr_confidence=doc.ocr_confidence,
            extraction_status=doc.extraction_status,
            extraction_error=doc.extraction_error,
            raw_text=doc.raw_text,
            extracted_data_count=len(doc.extracted_data) if doc.extracted_data else 0,
            created_at=doc.created_at,
        )

    def get_document_text(self, document_id: int) -> dict:
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
        return {
            "id": doc.id,
            "text": doc.raw_text or "",
            "page_count": doc.page_count,
            "ocr_confidence": doc.ocr_confidence,
            "status": doc.extraction_status
        }

    def delete_document(self, document_id: int, actor: str = "Dr. K. S. Sharma") -> bool:
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")

        self.repo.delete(document_id, soft=True)

        self.audit.log(
            actor=actor,
            action="delete",
            entity_type="document",
            entity_id=document_id,
            description=f"Soft deleted document '{doc.file_name}' (ID: {document_id})"
        )
        return True
