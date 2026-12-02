# Documentation Index (`v3.2`)

Canonical documentation is organized into a **5-Tier Numbered Pod Hierarchy** plus ADRs, visual gallery, and archived legacy specs.

| Tier / Folder | Scope | Entry Point |
|---|---|---|
| `00-onboarding/` | Master reading matrix, local setup, quickstart | [00-onboarding/README.md](00-onboarding/README.md) |
| `01-product-requirements/` | BRD, FRs, Use Cases, NFRs, Document Intelligence PRD, Patient Registration, IPD/OPD Workflows, Physician Dashboard, Patient 360° (31 Categories) | [01-product-requirements/](01-product-requirements/) |
| `02-system-architecture/` | System Architecture (bounded contexts), Tech Stack (React `18.3.1` lock), Data Models (`v3.1`/`v3.2`), Complete REST API Spec | [02-system-architecture/](02-system-architecture/) |
| `03-ai-and-clinical-pipeline/` | LangGraph orchestration, OCR/parsing, clinical extraction, timeline/diff, zero-hallucination grounding, encounter verification, error evaluation | [03-ai-and-clinical-pipeline/](03-ai-and-clinical-pipeline/) |
| `04-governance-and-frontend/` | UI/UX design system, PII/security, audit trail, testing strategy, physician access control, 74-test scenarios, implementation status | [04-governance-and-frontend/](04-governance-and-frontend/) |
| `05-data-and-datasets/` | Dataset catalog, UCI/Synthea/FHIR import mapping & codebook safety, data provenance, synthetic demo seed | [05-data-and-datasets/](05-data-and-datasets/) |
| `adr/` | Architecture Decision Records (`0001` static demo fallback, `0002` clinician session auth, `0003` bounded contexts) | [adr/](adr/) |
| `SCREENSHOTS.md` | Visual use-case gallery (`screenshots/`) | [SCREENSHOTS.md](SCREENSHOTS.md) |
| `archive/` | Historical v2 flat specs & prompts (read-only reference) | [archive/README.md](archive/README.md) |

Root agent instructions: [../CLAUDE.md](../CLAUDE.md) · Grounding eval report: [../eval/eval_report.md](../eval/eval_report.md).
