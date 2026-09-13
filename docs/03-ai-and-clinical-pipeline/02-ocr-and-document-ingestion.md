# OCR & Document Ingestion Pipeline Specification

> **Document ID:** DOC-03-OCR  
> **Status:** FINALIZED — v2.5

---

## 1. The Multi-Engine Parsing Challenge

Indian hospital records and diagnostic lab PDFs exhibit severe formatting challenges:
- **Tabular Blood Tests:** Multi-column tables with `Test Name`, `Observed Value`, `Unit`, and `Biological Reference Interval`.
- **Merged Columns / Jumbled Text:** Naive text extractors extract text in left-to-right order across columns, mixing test names with adjacent reference ranges.
- **Scanned / Photographed Pages:** Skewed angles, low contrast, mobile camera shadows, handwritten notes.

---

## 2. Ingestion Pipeline Architecture

```mermaid
flowchart TD
    Doc[Uploaded File: PDF or Image] --> Check{Is Scanned Image?}
    
    Check -->|Scanned / Image| Pillow[Pillow Preprocessing: Grayscale + Binarization + Deskew]
    Pillow --> Tesseract[Pytesseract 0.3+ OCR Engine]
    
    Check -->|Digital PDF| Dual[Dual-Engine Ingestion]
    Dual --> Plumber[pdfplumber 0.11+ Table Bounding Box Parser]
    Dual --> Fitz[PyMuPDF 1.24+ Linear Text Stream Parser]
    
    Plumber --> TableRecon[Table Grid Reconstruction -> Markdown Format]
    Fitz --> NarrativeStream[Narrative Stream Aggregator]
    Tesseract --> OCRStream[OCR Text Stream]
    
    TableRecon --> VerificationGate{Verification Gate: >50 chars & >=3 medical terms?}
    NarrativeStream --> VerificationGate
    OCRStream --> VerificationGate
    
    VerificationGate -->|PASS| CleanStream[Verified Clean Text Stream -> Node 1 PII Redaction]
    VerificationGate -->|FAIL| DiagnosticError[extraction_status = 'failed' + Diagnostic Log]
```

---

## 3. Pre-Extraction Verification Gate

Before any document text is passed to LLM prompts, the text stream must pass through the **Verification Gate** in `backend/app/services/document_reader.py`:

```python
def verify_extracted_text(text: str) -> tuple[bool, str]:
    if not text or len(text.strip()) < 50:
        return False, "Extracted text length is under 50 characters (insufficient content or blank document)."
    
    # Check for at least 3 recognizable clinical markers
    matched_terms = [term for term in CLINICAL_VOCABULARY if term.lower() in text.lower()]
    if len(matched_terms) < 3:
        return False, f"Document contains insufficient medical terminology (found {len(matched_terms)} markers)."
        
    return True, "Verification successful."
```
