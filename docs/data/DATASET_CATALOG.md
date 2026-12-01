# Clinical & Cardiology Dataset Catalog

| Dataset ID | Name | Source / License | Supported Adapter | Provenance Tag | Permitted Usage |
|---|---|---|---|---|---|
| `synthea-cardio-csv` | Synthea Synthetic Cardiology Cohort (CSV) | MITRE Synthea (Apache 2.0) | `synthea_csv` | `SYNTHETIC` | UI workflow testing, longitudinal timeline & encounter testing |
| `hl7-fhir-r4-bundle` | HL7 FHIR R4 Patient Bundle (JSON) | HL7 / Synthea FHIR R4 (CC0 / Apache 2.0) | `fhir_bundle` | `SYNTHETIC` / `PUBLIC_DATASET` | Interoperability & structured observation ingestion |
| `uci-heart-disease` | UCI Heart Disease Dataset (Cleveland / Hungarian / VA / Switzerland) | UCI ML Repository (`archive.ics.uci.edu/dataset/45`, CC BY 4.0) | `uci_heart_csv` | `PUBLIC_DATASET` | Structured tabular cardiology feature import & codebook validation |
| `mimic-iv-note` | MIMIC-IV / PhysioNet De-Identified Clinical Notes | PhysioNet Credentialed DUA (Not bundled!) | Restricted external pipeline only | `RESTRICTED_RESEARCH_DATASET` | Credentialed offline factuality & hallucination research only (requires signed DUA; never committed to repo) |

## Governance Rules
1. Credentialed datasets (e.g., MIMIC-III/IV) are **never** bundled, committed, or fetched without institutional PhysioNet credentialing.
2. Every imported record stores `DatasetImportRecord` metadata (`source_checksum`, `dataset_version`, `license`, `id_mappings`, `validation_errors`).
