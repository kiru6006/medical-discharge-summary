# ADR 0002: Demo Clinician Session Authentication

- **Status:** Accepted (demo scope)
- **Context:** Patient 360° needs per-clinician access rules without a hospital SSO.
- **Decision:** Seven seeded `HealthcareProfessional` accounts log in via `POST /auth/login` (shared placeholder PIN) and receive a server-side `PhysicianSession` bearer token. Access is enforced on the backend per patient/encounter through `primary_physician_id` or `CareTeamAssignment`; unauthorized access returns `403`. With `AUTH_ENABLED=False` and no `Authorization` header, requests resolve to the primary seeded cardiologist so legacy tests and local dev keep working.
- **Consequences:** Realistic authorization behaviour for demos and tests. The PIN and the no-header fallback are not production security; replace with institutional SSO before real use.
