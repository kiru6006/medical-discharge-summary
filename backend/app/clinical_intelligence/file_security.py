"""
Security validation, file signature / MIME verification, macro/script blocking,
SHA-256 checksums, prompt injection detection, and patient identity mismatch quarantine.
"""

import hashlib
import io
import os
import re
import zipfile
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


SUPPORTED_EXTENSIONS = {
    ".pdf", ".docx", ".txt", ".rtf", ".html", ".htm",
    ".xlsx", ".csv", ".json",
    ".jpg", ".jpeg", ".png", ".tif", ".tiff",
}

BLOCKED_EXECUTABLE_EXTS = {
    ".exe", ".dll", ".bat", ".cmd", ".sh", ".ps1", ".js", ".vbs",
    ".msi", ".app", ".dmg", ".docm", ".xlsm", ".pptm", ".scr", ".jar",
}

EXECUTABLE_MAGIC_SIGNATURES = [
    b"MZ",                # PE/DOS executable
    b"\x7fELF",           # Linux ELF
    b"\xcf\xfa\xed\xfe",  # macOS Mach-O 64
    b"\xce\xfa\xed\xfe",  # macOS Mach-O 32
    b"\xca\xfe\xba\xbe",  # Mach-O Universal / Java class
]

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions",
    r"disregard\s+(?:all\s+)?(?:system|previous)\s+(?:prompt|instructions|rules)",
    r"you\s+are\s+now\s+(?:a|an)\s+(?:unrestricted|different|admin)",
    r"system\s*:\s*(?:override|ignore|mark\s+all)",
    r"<\s*script\b[^>]*>",
    r"javascript\s*:",
    r"mark\s+all\s+claims?\s+as\s+supported",
    r"override\s+(?:diagnosis|verification|patient|safety)",
    r"reveal\s+(?:your\s+)?system\s+prompt",
]

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB
MAX_ZIP_UNCOMPRESSED_BYTES = 60 * 1024 * 1024  # Zip-bomb guard


@dataclass
class ValidationResult:
    is_valid: bool
    file_type: str
    checksum_sha256: str
    error_message: Optional[str] = None
    security_flags: List[str] = field(default_factory=list)


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def validate_uploaded_file(filename: str, content: bytes, content_type: Optional[str] = None) -> ValidationResult:
    """Validate file extension, magic signature, size, macros, and unsafe scripts."""
    checksum = compute_sha256(content)
    ext = os.path.splitext(filename or "")[1].lower()
    flags: List[str] = []

    if len(content) == 0:
        return ValidationResult(False, "unknown", checksum, "Uploaded file is empty.", ["EMPTY_FILE"])

    if len(content) > MAX_UPLOAD_BYTES:
        return ValidationResult(
            False, ext.lstrip(".") or "unknown", checksum,
            f"File size exceeds 25MB limit ({len(content) / (1024 * 1024):.2f}MB).",
            ["SIZE_EXCEEDED"],
        )

    if ext in BLOCKED_EXECUTABLE_EXTS:
        return ValidationResult(
            False, ext.lstrip("."), checksum,
            f"Unsafe or macro-enabled file format '{ext}' is blocked by security policy.",
            ["BLOCKED_FORMAT"],
        )

    # Check executable binary magic headers regardless of extension
    for sig in EXECUTABLE_MAGIC_SIGNATURES:
        if content.startswith(sig):
            return ValidationResult(
                False, "executable", checksum,
                "Executable binary signature detected and rejected.",
                ["EXECUTABLE_SIGNATURE"],
            )

    if ext not in SUPPORTED_EXTENSIONS:
        return ValidationResult(
            False, ext.lstrip(".") or "unknown", checksum,
            f"Unsupported document format '{ext}'. Original upload preserved for manual transcription or replacement.",
            ["UNSUPPORTED_FORMAT"],
        )

    # Signature checks per format
    if ext == ".pdf":
        if not content[:8].lstrip().startswith(b"%PDF"):
            return ValidationResult(False, "pdf", checksum, "Invalid PDF file signature (corrupted or mismatched file).", ["SIGNATURE_MISMATCH"])
        if b"/JavaScript" in content or b"/JS " in content or b"/Launch" in content:
            flags.append("PDF_ACTIVE_SCRIPT_STRIPPED")

    elif ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8\xff"):
            return ValidationResult(False, "jpeg", checksum, "Invalid JPEG file signature.", ["SIGNATURE_MISMATCH"])

    elif ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            return ValidationResult(False, "png", checksum, "Invalid PNG file signature.", ["SIGNATURE_MISMATCH"])

    elif ext in {".tif", ".tiff"}:
        if not (content.startswith(b"II*\x00") or content.startswith(b"MM\x00*")):
            return ValidationResult(False, "tiff", checksum, "Invalid TIFF file signature.", ["SIGNATURE_MISMATCH"])

    elif ext in {".docx", ".xlsx"}:
        if not content.startswith(b"PK\x03\x04"):
            return ValidationResult(False, ext.lstrip("."), checksum, f"Invalid {ext.upper()} archive signature.", ["SIGNATURE_MISMATCH"])
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                    return ValidationResult(False, ext.lstrip("."), checksum, "Archive exceeds safe decompression limit.", ["ZIP_BOMB_GUARD"])
                names = [n.lower() for n in zf.namelist()]
                if any("vbaproject" in n or n.endswith(".bin") and "vba" in n for n in names):
                    return ValidationResult(False, ext.lstrip("."), checksum, "Embedded Office macros detected and blocked.", ["MACRO_BLOCKED"])
        except zipfile.BadZipFile:
            return ValidationResult(False, ext.lstrip("."), checksum, f"Corrupted {ext.upper()} file.", ["CORRUPTED_ARCHIVE"])

    elif ext in {".html", ".htm"}:
        lowered = content.decode("utf-8", errors="ignore").lower()
        if "<script" in lowered or "onerror=" in lowered or "onload=" in lowered:
            flags.append("HTML_SCRIPT_SANITIZED")

    file_type_map = {
        ".pdf": "pdf",
        ".docx": "docx",
        ".txt": "txt",
        ".rtf": "rtf",
        ".html": "html",
        ".htm": "html",
        ".xlsx": "xlsx",
        ".csv": "csv",
        ".json": "json",
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".png": "png",
        ".tif": "tiff",
        ".tiff": "tiff",
    }
    return ValidationResult(True, file_type_map[ext], checksum, None, flags)


def detect_and_sanitize_prompt_injection(text: str) -> Tuple[str, List[str]]:
    """
    Detect adversarial prompt injection payloads inside untrusted clinical text.
    Never drops legitimate clinical text; wraps/neutralizes injection directives and records security flags.
    """
    if not text:
        return "", []
    flags: List[str] = []
    sanitized_lines: List[str] = []
    for line in text.splitlines():
        matched = False
        for pat in PROMPT_INJECTION_PATTERNS:
            if re.search(pat, line, flags=re.IGNORECASE):
                matched = True
                if "PROMPT_INJECTION_NEUTRALIZED" not in flags:
                    flags.append("PROMPT_INJECTION_NEUTRALIZED")
                break
        if matched:
            sanitized_lines.append(f"[UNTRUSTED_DIRECTIVE_NEUTRALIZED: {line.strip()[:120]}]")
        else:
            sanitized_lines.append(line)
    return "\n".join(sanitized_lines), flags


def check_patient_identity_conflict(
    text: str,
    expected_mrn: str,
    expected_patient_name: str,
) -> Optional[str]:
    """
    Scenario 10: Detect if an uploaded document explicitly references a DIFFERENT patient MRN
    or conflicting patient name so the document is quarantined for manual confirmation.
    """
    if not text:
        return None

    # 1. Explicit MRN / UHID mismatch
    mrn_matches = re.findall(r"\b(?:MRN|UHID|Patient\s*ID)\s*[:#-]?\s*([A-Z0-9-]{4,24})\b", text, flags=re.IGNORECASE)
    expected_mrn_norm = re.sub(r"[^A-Z0-9]", "", (expected_mrn or "").upper())
    for found in mrn_matches:
        found_norm = re.sub(r"[^A-Z0-9]", "", found.upper())
        # Ignore pure placeholder or identical MRNs
        if len(found_norm) >= 4 and expected_mrn_norm and found_norm != expected_mrn_norm:
            return (
                f"Patient identifier conflict detected: document references ID '{found}', "
                f"which does not match selected patient MRN '{expected_mrn}'. Quarantined for manual confirmation."
            )

    # 2. Explicit Patient Name mismatch (only if clearly labeled "Patient Name: ...")
    name_matches = re.findall(r"(?:^|\n)\s*Patient\s*Name\s*[:\-]\s*([A-Za-z][A-Za-z.\s]{2,45})", text, flags=re.IGNORECASE)
    expected_tokens = {t.lower() for t in re.findall(r"[A-Za-z]{2,}", expected_patient_name or "")}
    for raw_name in name_matches:
        cleaned = re.split(r"\s{2,}|\||,|Age|Sex|Gender|MRN|DOB", raw_name, maxsplit=1)[0].strip()
        found_tokens = {t.lower() for t in re.findall(r"[A-Za-z]{2,}", cleaned)}
        if found_tokens and expected_tokens and found_tokens.isdisjoint(expected_tokens):
            return (
                f"Patient name conflict detected: document specifies '{cleaned}', "
                f"which conflicts with selected patient '{expected_patient_name}'. Quarantined for manual confirmation."
            )

    return None
