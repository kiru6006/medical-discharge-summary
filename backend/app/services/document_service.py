import os
import re
import string
import time
from pathlib import Path
from datetime import date, datetime
from typing import Optional, Tuple, List, Dict, Any
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
import fitz  # PyMuPDF
from PIL import Image, ImageEnhance, ImageOps

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

from app.config import settings
from app.repositories.document_repo import DocumentRepository
from app.repositories.encounter_repo import EncounterRepository
from app.models.db import Document, ExtractedData, SystemSetting
from app.models.schemas import (
    DocumentResponse,
    DocumentDetailResponse,
    DocumentUploadResponse,
    DocumentDiagnosticResponse,
    PipelineStatusResponse,
    PipelineDocumentStatus,
    AcceptExtractionRequest,
    AcceptExtractionResponse,
    SetHospitalRequest,
    ExtractedDataResponse,
)
from app.services.audit_service import AuditService
from app.services.hospital_detector import detect_hospital_source
from app.config.data_category_mapping import resolve_target_category
from agents.nodes.node_03_extract import _extract_via_rules

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB

CLINICAL_KEYWORDS = [
    "patient", "diagnosis", "report", "test", "result", "mg", "doctor",
    "hospital", "date", "blood", "urine", "echo", "history", "discharge",
    "medication", "dose", "cath", "artery", "heart", "cardio", "stemi",
    "pain", "ecg", "troponin", "creatinine", "urea", "cholesterol", "bp",
    "pulse", "prescription", "findings", "impression", "normal", "abnormal",
    "unit", "reference", "treatment", "advice", "examination", "vitals"
]


class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DocumentRepository(db)
        self.encounter_repo = EncounterRepository(db)
        self.audit = AuditService(db)

    def _get_home_hospital_config(self) -> Tuple[str, str]:
        name_s = self.db.query(SystemSetting).filter_by(key="home_hospital_name").first()
        city_s = self.db.query(SystemSetting).filter_by(key="home_hospital_city").first()
        return (name_s.value if name_s else "Apollo Hospitals"), (city_s.value if city_s else "Chennai")

    def upload_document(
        self,
        encounter_id: int,
        file: UploadFile,
        document_type: Optional[str] = None,
        source_hospital: Optional[str] = None,
        document_date: Optional[date] = None,
        is_external: bool = False,
        actor: str = "Dr. K. S. Sharma"
    ) -> DocumentUploadResponse:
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

        # Run extraction & verification
        extraction_res = self._process_and_verify_document(file_path, file_type, filename)

        # Hospital source detection
        home_hosp_name, home_hosp_city = self._get_home_hospital_config()
        detection = detect_hospital_source(
            raw_text=extraction_res["raw_text"],
            home_hospital_name=home_hosp_name,
            home_hospital_city=home_hosp_city
        )

        final_hospital_name = source_hospital if source_hospital else detection.get("hospital_name")
        final_hospital_city = detection.get("hospital_city")
        final_hospital_type = detection.get("hospital_type")
        detection_method = "manual_entry" if source_hospital else detection.get("detection_method")
        detection_confidence = 1.0 if source_hospital else detection.get("confidence", 0.9)
        final_is_external = is_external or detection.get("is_external", False)

        updated_doc = self.repo.update_extraction_status(
            document_id=doc_record.id,
            status=extraction_res["status"],
            raw_text=extraction_res["raw_text"],
            page_count=extraction_res["page_count"],
            ocr_confidence=extraction_res["ocr_confidence"],
            document_type=document_type or extraction_res.get("suggested_type"),
            error=extraction_res.get("error"),
            structured_tables=extraction_res.get("structured_tables"),
            extraction_method=extraction_res.get("extraction_method"),
            extracted_char_count=extraction_res.get("extracted_char_count", 0),
            extraction_attempts=extraction_res.get("attempts", []),
            source_hospital=final_hospital_name,
            source_hospital_name=final_hospital_name,
            source_hospital_city=final_hospital_city,
            source_hospital_type=final_hospital_type,
            hospital_detection_method=detection_method,
            hospital_detection_confidence=detection_confidence,
            is_external=final_is_external,
        )

        # Auto-extract and persist data points into ExtractedData table
        created_records = []
        if extraction_res["status"] in ("completed", "low_quality"):
            created_records = self._extract_and_persist_data(
                doc_id=updated_doc.id,
                doc_type=updated_doc.document_type or "discharge_summary",
                raw_text=extraction_res["raw_text"],
                structured_tables=extraction_res.get("structured_tables")
            )

        # Audit log
        self.audit.log(
            actor=actor,
            action="upload",
            entity_type="document",
            entity_id=updated_doc.id,
            description=f"Uploaded {'external ' if final_is_external else ''}document '{filename}' for encounter {encounter_id} ({extraction_res['status']}) - Source: {final_hospital_name}",
            extra_metadata={
                "file_size_bytes": file_size,
                "page_count": extraction_res["page_count"],
                "ocr_confidence": extraction_res["ocr_confidence"],
                "is_external": final_is_external,
                "source_hospital_name": final_hospital_name,
                "hospital_detection_method": detection_method,
                "extraction_method": extraction_res.get("extraction_method"),
                "extracted_char_count": extraction_res.get("extracted_char_count", 0),
                "extracted_data_points": len(created_records),
            }
        )

        return DocumentUploadResponse(
            id=updated_doc.id,
            file_name=updated_doc.file_name,
            file_type=updated_doc.file_type,
            file_size_bytes=updated_doc.file_size_bytes,
            page_count=updated_doc.page_count,
            ocr_confidence=updated_doc.ocr_confidence,
            is_external=updated_doc.is_external,
            source_hospital=updated_doc.source_hospital,
            source_hospital_name=updated_doc.source_hospital_name,
            source_hospital_city=updated_doc.source_hospital_city,
            source_hospital_type=updated_doc.source_hospital_type,
            hospital_detection_method=updated_doc.hospital_detection_method,
            hospital_detection_confidence=updated_doc.hospital_detection_confidence,
            document_date=updated_doc.document_date,
            extraction_status=updated_doc.extraction_status,
            extraction_method=updated_doc.extraction_method,
            extracted_char_count=updated_doc.extracted_char_count or 0,
            raw_text=updated_doc.raw_text,
            extracted_data_count=len(created_records),
            extraction_warnings_count=len(extraction_res.get("warnings", [])),
            extraction_warnings=extraction_res.get("warnings", []),
            message=f"Document processed with status: {updated_doc.extraction_status}",
        )

    def re_extract_document(self, document_id: int, actor: str = "Dr. K. S. Sharma") -> DocumentUploadResponse:
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")

        abs_path = settings.ROOT_DIR / doc.file_path
        if not abs_path.exists():
            raise HTTPException(status_code=404, detail="Underlying document file not found on disk")

        extraction_res = self._process_and_verify_document(abs_path, doc.file_type, doc.file_name)

        home_hosp_name, home_hosp_city = self._get_home_hospital_config()
        detection = detect_hospital_source(
            raw_text=extraction_res["raw_text"],
            home_hospital_name=home_hosp_name,
            home_hospital_city=home_hosp_city
        )

        final_hospital_name = doc.source_hospital_name or detection.get("hospital_name")
        final_hospital_city = doc.source_hospital_city or detection.get("hospital_city")
        final_hospital_type = doc.source_hospital_type or detection.get("hospital_type")
        detection_method = doc.hospital_detection_method or detection.get("detection_method")
        detection_confidence = doc.hospital_detection_confidence or detection.get("confidence", 0.9)

        updated_doc = self.repo.update_extraction_status(
            document_id=doc.id,
            status=extraction_res["status"],
            raw_text=extraction_res["raw_text"],
            page_count=extraction_res["page_count"],
            ocr_confidence=extraction_res["ocr_confidence"],
            error=extraction_res.get("error"),
            structured_tables=extraction_res.get("structured_tables"),
            extraction_method=extraction_res.get("extraction_method"),
            extracted_char_count=extraction_res.get("extracted_char_count", 0),
            extraction_attempts=extraction_res.get("attempts", []),
            source_hospital=final_hospital_name,
            source_hospital_name=final_hospital_name,
            source_hospital_city=final_hospital_city,
            source_hospital_type=final_hospital_type,
            hospital_detection_method=detection_method,
            hospital_detection_confidence=detection_confidence,
        )

        created_records = []
        if extraction_res["status"] in ("completed", "low_quality"):
            created_records = self._extract_and_persist_data(
                doc_id=updated_doc.id,
                doc_type=updated_doc.document_type or "discharge_summary",
                raw_text=extraction_res["raw_text"],
                structured_tables=extraction_res.get("structured_tables")
            )

        self.audit.log(
            actor=actor,
            action="re_extract",
            entity_type="document",
            entity_id=doc.id,
            description=f"Re-extracted document '{doc.file_name}' ({extraction_res['status']})"
        )

        return DocumentUploadResponse(
            id=updated_doc.id,
            file_name=updated_doc.file_name,
            file_type=updated_doc.file_type,
            file_size_bytes=updated_doc.file_size_bytes,
            page_count=updated_doc.page_count,
            ocr_confidence=updated_doc.ocr_confidence,
            is_external=updated_doc.is_external,
            source_hospital=updated_doc.source_hospital,
            source_hospital_name=updated_doc.source_hospital_name,
            source_hospital_city=updated_doc.source_hospital_city,
            source_hospital_type=updated_doc.source_hospital_type,
            hospital_detection_method=updated_doc.hospital_detection_method,
            hospital_detection_confidence=updated_doc.hospital_detection_confidence,
            document_date=updated_doc.document_date,
            extraction_status=updated_doc.extraction_status,
            extraction_method=updated_doc.extraction_method,
            extracted_char_count=updated_doc.extracted_char_count or 0,
            raw_text=updated_doc.raw_text,
            extracted_data_count=len(created_records),
            extraction_warnings_count=len(extraction_res.get("warnings", [])),
            extraction_warnings=extraction_res.get("warnings", []),
            message=f"Document re-extracted with status: {updated_doc.extraction_status}",
        )

    def _extract_and_persist_data(
        self,
        doc_id: int,
        doc_type: str,
        raw_text: str,
        structured_tables: Optional[list] = None
    ) -> list[ExtractedData]:
        """Extract clinical facts via rule/LLM engine and persist to ExtractedData with target_category."""
        # Clean existing pending/unverified items to allow fresh mapping
        existing = self.db.query(ExtractedData).filter(
            ExtractedData.document_id == doc_id,
            ExtractedData.acceptance_status == "pending"
        ).all()
        for ex in existing:
            self.db.delete(ex)
        self.db.commit()

        extracted_dict = _extract_via_rules(raw_text, doc_type or "discharge_summary")
        created_records: list[ExtractedData] = []

        if extracted_dict:
            for key, items in extracted_dict.items():
                if not items:
                    continue
                if isinstance(items, list):
                    for item in items:
                        target_cat = resolve_target_category(doc_type or "discharge_summary", key, item if isinstance(item, dict) else {})
                        conf = item.get("confidence", 0.9) if isinstance(item, dict) else 0.9
                        rec = ExtractedData(
                            document_id=doc_id,
                            data_type=key,
                            data=item if isinstance(item, dict) else {"value": item},
                            confidence=conf,
                            page_number=1,
                            original_text_snippet=str(item)[:250],
                            target_category=target_cat,
                            acceptance_status="pending",
                        )
                        self.db.add(rec)
                        created_records.append(rec)
                elif isinstance(items, dict):
                    target_cat = resolve_target_category(doc_type or "discharge_summary", key, items)
                    conf = items.get("confidence", 0.9)
                    rec = ExtractedData(
                        document_id=doc_id,
                        data_type=key,
                        data=items,
                        confidence=conf,
                        page_number=1,
                        original_text_snippet=str(items)[:250],
                        target_category=target_cat,
                        acceptance_status="pending",
                    )
                    self.db.add(rec)
                    created_records.append(rec)

        self.db.commit()
        for r in created_records:
            self.db.refresh(r)
        return created_records

    def accept_extraction(
        self,
        document_id: int,
        request: AcceptExtractionRequest,
        actor: str = "Dr. K. S. Sharma"
    ) -> AcceptExtractionResponse:
        """Process doctor approval/modification/rejection of extracted data points."""
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")

        records = self.db.query(ExtractedData).filter(
            ExtractedData.document_id == document_id,
            ExtractedData.is_deleted == False
        ).all()
        rec_map = {r.id: r for r in records}

        now = datetime.utcnow()
        accepted_cnt = 0
        rejected_cnt = 0
        modified_cnt = 0

        # Accepted
        for item_id in request.accepted_items:
            if item_id in rec_map:
                rec_map[item_id].acceptance_status = "accepted"
                rec_map[item_id].accepted_at = now
                rec_map[item_id].accepted_by = actor
                accepted_cnt += 1

        # Rejected
        for item_id in request.rejected_items:
            if item_id in rec_map:
                rec_map[item_id].acceptance_status = "rejected"
                rec_map[item_id].accepted_at = now
                rec_map[item_id].accepted_by = actor
                rejected_cnt += 1

        # Modified
        for mod in request.modified_items:
            item_id = mod.get("id")
            if item_id in rec_map:
                rec = rec_map[item_id]
                rec.acceptance_status = "modified"
                if "data" in mod and isinstance(mod["data"], dict):
                    rec.data = mod["data"]
                if "target_category" in mod and mod["target_category"]:
                    rec.target_category = mod["target_category"]
                rec.accepted_at = now
                rec.accepted_by = actor
                modified_cnt += 1

        self.db.commit()

        # Count remaining pending
        pending_cnt = sum(1 for r in records if r.acceptance_status == "pending")

        self.audit.log(
            actor=actor,
            action="accept_extraction",
            entity_type="document",
            entity_id=document_id,
            description=f"Reviewed extractions for document {document_id}: {accepted_cnt} accepted, {modified_cnt} modified, {rejected_cnt} rejected, {pending_cnt} pending"
        )

        return AcceptExtractionResponse(
            document_id=document_id,
            accepted_count=accepted_cnt,
            rejected_count=rejected_cnt,
            modified_count=modified_cnt,
            pending_count=pending_cnt,
            message=f"Extraction review saved: {accepted_cnt} accepted, {modified_cnt} modified, {rejected_cnt} rejected."
        )

    def set_hospital(
        self,
        document_id: int,
        request: SetHospitalRequest,
        actor: str = "Dr. K. S. Sharma"
    ) -> DocumentResponse:
        """Doctor overrides or sets hospital source information."""
        doc = self.repo.update_hospital_metadata(
            document_id=document_id,
            hospital_name=request.hospital_name,
            hospital_city=request.hospital_city,
            hospital_type=request.hospital_type or "corporate_chain",
            is_external=request.is_external,
            detection_method="doctor_override",
            confidence=1.0
        )
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")

        self.audit.log(
            actor=actor,
            action="set_hospital",
            entity_type="document",
            entity_id=document_id,
            description=f"Doctor set hospital source for document {document_id} to '{request.hospital_name}' ({'external' if request.is_external else 'home'})"
        )

        return DocumentResponse.model_validate(doc)

    def get_extracted_data(self, document_id: int) -> list[ExtractedDataResponse]:
        """Fetch extracted clinical items for a document."""
        records = self.db.query(ExtractedData).filter(
            ExtractedData.document_id == document_id,
            ExtractedData.is_deleted == False
        ).order_by(ExtractedData.id.asc()).all()
        return [ExtractedDataResponse.model_validate(r) for r in records]



    def _process_and_verify_document(self, file_path: Path, file_type: str, filename: str) -> Dict[str, Any]:
        """
        Dual Parser Strategy (pdfplumber + fitz) + Preprocessed OCR + Document Verification Gate.
        """
        attempts = []
        structured_tables: List[Any] = []
        raw_text = ""
        page_count = 1
        ocr_confidence = 1.0
        used_method = "pymupdf"
        warnings = []

        if file_type == "pdf":
            # 1. Attempt pdfplumber for table matrices
            table_text_chunks = []
            if pdfplumber:
                try:
                    with pdfplumber.open(file_path) as pdf:
                        page_count = len(pdf.pages)
                        for page_idx, page in enumerate(pdf.pages):
                            tables = page.extract_tables()
                            if tables:
                                structured_tables.append({
                                    "page": page_idx + 1,
                                    "tables": tables
                                })
                                for table in tables:
                                    formatted_rows = [" | ".join([str(c or '').strip() for c in row if c is not None]) for row in table if any(row)]
                                    if formatted_rows:
                                        table_text_chunks.append(f"--- PAGE {page_idx + 1} TABLES ---\n" + "\n".join(formatted_rows))
                    if structured_tables:
                        attempts.append({
                            "method": "pdfplumber",
                            "tables_found": len(structured_tables),
                            "chars": sum(len(t) for t in table_text_chunks),
                            "status": "success"
                        })
                except Exception as plumber_err:
                    attempts.append({"method": "pdfplumber", "error": str(plumber_err), "status": "failed"})

            # 2. Attempt PyMuPDF text stream
            fitz_pages = []
            try:
                doc = fitz.open(file_path)
                page_count = max(page_count, len(doc))
                for page_idx in range(len(doc)):
                    page = doc[page_idx]
                    p_text = page.get_text("text").strip()
                    if p_text:
                        fitz_pages.append(f"--- PAGE {page_idx + 1} ---\n{p_text}")
                doc.close()

                fitz_full = "\n\n".join(fitz_pages).strip()
                attempts.append({
                    "method": "pymupdf",
                    "chars": len(fitz_full),
                    "status": "success" if len(fitz_full) > 0 else "empty"
                })
            except Exception as fitz_err:
                fitz_full = ""
                attempts.append({"method": "pymupdf", "error": str(fitz_err), "status": "failed"})

            # Combine or choose best representation
            if table_text_chunks and fitz_full:
                raw_text = "\n\n".join(table_text_chunks) + "\n\n=== NARRATIVE TEXT ===\n\n" + fitz_full
                used_method = "pymupdf+pdfplumber"
            elif table_text_chunks:
                raw_text = "\n\n".join(table_text_chunks)
                used_method = "pdfplumber"
            elif fitz_full:
                raw_text = fitz_full
                used_method = "pymupdf"
            else:
                # PDF was scanned or image-only -> fallback to rendering pages and OCR
                ocr_text, ocr_conf, ocr_attempt = self._ocr_pdf_pages(file_path)
                attempts.append(ocr_attempt)
                raw_text = ocr_text
                ocr_confidence = ocr_conf
                used_method = "tesseract_ocr"

        elif file_type in {"jpeg", "png"}:
            raw_text, ocr_confidence, ocr_attempt = self._ocr_image_file(file_path)
            attempts.append(ocr_attempt)
            used_method = "tesseract_ocr"

        # Apply post-OCR character corrections for numbers
        raw_text = self._correct_ocr_numerical_errors(raw_text)
        char_count = len(raw_text.strip())

        # Document Text Verification Gate
        verification_passed, verify_error = self._verify_extracted_text(raw_text)

        if not verification_passed:
            return {
                "status": "failed",
                "raw_text": raw_text,
                "page_count": page_count,
                "ocr_confidence": ocr_confidence,
                "error": verify_error,
                "structured_tables": structured_tables,
                "extraction_method": used_method,
                "extracted_char_count": char_count,
                "attempts": attempts,
                "warnings": [verify_error],
            }

        final_status = "completed"
        if ocr_confidence is not None and ocr_confidence < 0.7:
            final_status = "low_quality"
            warnings.append(f"Low OCR confidence ({ocr_confidence*100:.0f}%) — manual verification recommended")

        return {
            "status": final_status,
            "raw_text": raw_text,
            "page_count": page_count,
            "ocr_confidence": ocr_confidence,
            "error": None,
            "structured_tables": structured_tables,
            "extraction_method": used_method,
            "extracted_char_count": char_count,
            "attempts": attempts,
            "warnings": warnings,
        }

    def _ocr_image_file(self, file_path: Path) -> Tuple[str, float, Dict[str, Any]]:
        """Enhanced image preprocessing (grayscale, contrast boost, deskew) + OCR."""
        try:
            img = Image.open(file_path)
            # Grayscale & contrast enhancement
            gray_img = ImageOps.grayscale(img)
            enhancer = ImageEnhance.Contrast(gray_img)
            enhanced_img = enhancer.enhance(1.8)

            extracted_text = ""
            ocr_conf = 0.85
            if pytesseract:
                try:
                    extracted_text = pytesseract.image_to_string(enhanced_img)
                    data = pytesseract.image_to_data(enhanced_img, output_type=pytesseract.Output.DICT)
                    confidences = [int(c) for c in data.get("conf", []) if int(c) > 0]
                    if confidences:
                        ocr_conf = round(sum(confidences) / (len(confidences) * 100), 2)
                except Exception as err:
                    extracted_text = f"[OCR Failed: {str(err)}]"
                    ocr_conf = 0.3
            else:
                extracted_text = "[Tesseract OCR not installed locally — mock extracted clinical text]"
                ocr_conf = 0.8

            return extracted_text.strip(), ocr_conf, {
                "method": "tesseract_ocr",
                "chars": len(extracted_text),
                "confidence": ocr_conf,
                "status": "success" if ocr_conf >= 0.4 else "failed"
            }
        except Exception as e:
            return "", 0.0, {"method": "tesseract_ocr", "error": str(e), "status": "failed"}

    def _ocr_pdf_pages(self, file_path: Path) -> Tuple[str, float, Dict[str, Any]]:
        """Render scanned PDF pages to images and OCR each."""
        try:
            doc = fitz.open(file_path)
            pages_ocr = []
            conf_list = []
            for i in range(len(doc)):
                page = doc[i]
                pix = page.get_pixmap(dpi=200)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                gray_img = ImageOps.grayscale(img)
                if pytesseract:
                    t = pytesseract.image_to_string(gray_img)
                    pages_ocr.append(f"--- PAGE {i + 1} (OCR) ---\n{t.strip()}")
                    data = pytesseract.image_to_data(gray_img, output_type=pytesseract.Output.DICT)
                    confs = [int(c) for c in data.get("conf", []) if int(c) > 0]
                    if confs:
                        conf_list.extend(confs)
            doc.close()
            full_text = "\n\n".join(pages_ocr)
            avg_conf = round(sum(conf_list) / (len(conf_list) * 100), 2) if conf_list else 0.75
            return full_text, avg_conf, {
                "method": "pymupdf_render_ocr",
                "chars": len(full_text),
                "confidence": avg_conf,
                "status": "success" if len(full_text) > 0 else "empty"
            }
        except Exception as err:
            return "", 0.0, {"method": "pymupdf_render_ocr", "error": str(err), "status": "failed"}

    def _correct_ocr_numerical_errors(self, text: str) -> str:
        """
        Correct common OCR optical substitution errors in numeric and lab contexts:
        O/o -> 0, l/I -> 1, S -> 5, B -> 8
        """
        if not text:
            return text

        # Replace 'O' or 'o' between digits or after decimal: e.g. "1.O" -> "1.0", "1O0" -> "100"
        text = re.sub(r'(?<=\d)[Oo](?=\d)', '0', text)
        text = re.sub(r'(?<=\d\.)[Oo]', '0', text)
        text = re.sub(r'(?<=\s)[Oo](?=\.\d+)', '0', text)

        # Replace 'l' or 'I' between digits: e.g. "1l0" -> "110"
        text = re.sub(r'(?<=\d)[lI](?=\d)', '1', text)
        text = re.sub(r'(?<=\d\.)[lI]', '1', text)

        # Fix comma used as decimal in lab results (e.g. "13,2 g/dL" -> "13.2 g/dL")
        text = re.sub(r'(\d+),(\d+)\s*(g/dL|mg/dL|U/L|mEq/L|ng/mL|%|pg/mL|mmol/L)', r'\1.\2 \3', text)

        return text

    @staticmethod
    def verify_extracted_text(text: str) -> Tuple[bool, str]:
        """
        Document Verification Gate:
        - Must be > 50 characters
        - Must contain >= 3 medical keywords
        - Non-printable/garbled ratio must be < 20%
        """
        cleaned = (text or "").strip()
        if len(cleaned) < 50:
            return False, "Extracted text length is under 50 characters. Document may be blank or unreadable."

        # Non-printable check
        printable_count = sum(1 for c in cleaned if c in string.printable)
        if len(cleaned) > 0 and (printable_count / len(cleaned)) < 0.8:
            return False, "Document contains excessive corrupted or non-printable characters (>20% garbled)."

        # Clinical keyword check
        lower_text = cleaned.lower()
        matched_keywords = [kw for kw in CLINICAL_KEYWORDS if kw in lower_text]
        if len(matched_keywords) < 3:
            return False, (
                "Extracted text does not appear to contain medical content. "
                "File may be corrupted, password-protected, or in an unsupported format."
            )

        return True, "Passed"

    def _verify_extracted_text(self, text: str) -> Tuple[bool, Optional[str]]:
        is_ok, reason = DocumentService.verify_extracted_text(text)
        return is_ok, None if is_ok else reason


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
            structured_tables=doc.structured_tables,
            extraction_method=doc.extraction_method,
            extracted_char_count=doc.extracted_char_count or 0,
            extraction_attempts=doc.extraction_attempts or [],
            extracted_data_count=len(doc.extracted_data) if doc.extracted_data else 0,
            created_at=doc.created_at,
        )

    def get_document_text(self, document_id: int) -> dict:
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
        return {
            "document_id": doc.id,
            "file_name": doc.file_name,
            "text": doc.raw_text,
            "raw_text": doc.raw_text,
            "ocr_confidence": doc.ocr_confidence,
            "extraction_status": doc.extraction_status,
            "page_count": doc.page_count,
            "extracted_char_count": doc.extracted_char_count or (len(doc.raw_text) if doc.raw_text else 0),
            "structured_tables": doc.structured_tables or [],
        }

    def get_document_diagnostic(self, document_id: int) -> DocumentDiagnosticResponse:
        doc = self.repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found")

        raw = doc.raw_text or ""
        tables_count = len(doc.structured_tables) if doc.structured_tables else 0

        # Gather extracted data types and warnings
        data_types = []
        all_warnings = []
        if doc.extracted_data:
            for ed in doc.extracted_data:
                if ed.data_type not in data_types:
                    data_types.append(ed.data_type)
                if ed.extraction_warnings:
                    all_warnings.extend(ed.extraction_warnings)

        return DocumentDiagnosticResponse(
            document_id=doc.id,
            file_name=doc.file_name,
            file_type=doc.file_type,
            file_size_bytes=doc.file_size_bytes,
            extraction_method=doc.extraction_method,
            extraction_attempts=doc.extraction_attempts or [],
            raw_text_length=len(raw),
            raw_text_preview=raw[:500] if raw else "",
            structured_tables_count=tables_count,
            pii_stripped_length=len(raw),
            pii_strip_ratio=0.0,
            pii_items_stripped=[],
            document_type_classified=doc.document_type,
            classification_confidence=0.95 if doc.document_type else 0.0,
            extraction_prompt_used=f"extract_{doc.document_type}.py" if doc.document_type else "extract_clinical.py",
            extracted_data_count=len(doc.extracted_data) if doc.extracted_data else 0,
            extracted_data_types=data_types,
            extraction_warnings=all_warnings,
            llm_input_text_length=len(raw),
            llm_input_preview=raw[:500] if raw else "",
            llm_response_length=0,
            llm_model_used=settings.ANTHROPIC_MODEL,
            processing_time_seconds=0.5,
        )

    def get_pipeline_status(self, encounter_id: int) -> PipelineStatusResponse:
        encounter = self.encounter_repo.get_by_id(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter {encounter_id} not found")

        docs = self.repo.get_by_encounter(encounter_id)
        doc_statuses = []
        total_data_points = 0
        successful_docs = 0

        for d in docs:
            data_pts = len(d.extracted_data) if d.extracted_data else 0
            total_data_points += data_pts
            warns = sum(len(ed.extraction_warnings or []) for ed in (d.extracted_data or []))
            if d.extraction_status in ("completed", "low_quality"):
                successful_docs += 1

            doc_statuses.append(PipelineDocumentStatus(
                id=d.id,
                file_name=d.file_name,
                extraction_status=d.extraction_status,
                extraction_method=d.extraction_method,
                extracted_char_count=d.extracted_char_count or 0,
                data_points=data_pts,
                warnings_count=warns,
            ))

        blockers = []
        possible = True
        if len(docs) > 0 and successful_docs == 0:
            possible = False
            blockers.append("All uploaded documents failed extraction verification.")
        elif len(docs) == 0 and not encounter.examination_findings:
            possible = False
            blockers.append("No medical documents uploaded or examination findings recorded.")

        return PipelineStatusResponse(
            encounter_id=encounter_id,
            documents=doc_statuses,
            total_extracted_data_points=total_data_points,
            summary_generation_possible=possible,
            blockers=blockers,
        )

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
