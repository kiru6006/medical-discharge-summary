# ADR 0003: Modular Bounded Contexts Alongside Legacy Layering

- **Status:** Accepted; refactor of oversized services pending
- **Context:** v2 code uses `routes/ → services/ → repositories/`. v3.1–v3.2 added large, cohesive capabilities.
- **Decision:** New capabilities are package-by-feature under `backend/app/`: `clinical_workspace/`, `clinical_intelligence/`, `verification/`, `imports/`. Each owns models, schemas and a service; routes stay in `app/routes/`. Legacy modules are untouched.
- **Frontend:** React is pinned to `18.3.1` to match `recharts ^2.13.0` and `@tanstack/react-table ^8.20.5` peer ranges.
- **Consequences:** Clear ownership and testable boundaries. Two layering styles coexist; `clinical_workspace/service.py` (~1.5k lines) should be split by sub-domain (registration, encounters, notes, patient360, longitudinal).
