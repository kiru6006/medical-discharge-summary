"""Base adapter & validation dataclasses for repeatable, idempotent dataset imports."""

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class ImportValidationResult:
    is_valid: bool
    source_checksum: str
    detected_columns: List[str] = field(default_factory=list)
    total_rows: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0
    errors: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ImportExecutionResult:
    import_uid: str
    dataset_name: str
    adapter_type: str
    data_category: str
    source_checksum: str
    is_dry_run: bool
    records_total: int
    records_imported: int
    records_skipped_duplicate: int
    records_failed: int
    validation_errors: List[Dict[str, Any]] = field(default_factory=list)
    id_mappings: List[Dict[str, Any]] = field(default_factory=list)
    status: str = "COMPLETED"


def sha256_text(payload: str) -> str:
    return hashlib.sha256((payload or "").encode("utf-8")).hexdigest()
