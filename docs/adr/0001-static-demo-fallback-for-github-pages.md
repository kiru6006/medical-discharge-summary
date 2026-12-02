# ADR 0001: Static Demo Fallback for GitHub Pages

- **Status:** Accepted (demo scope)
- **Context:** The frontend is deployed to GitHub Pages with no backend. `POST /api/v1/...` returns `405 Method Not Allowed`.
- **Decision:** `frontend/src/services/staticDemoAdapter.ts` serves a browser-local synthetic cohort when running on `*.github.io`, when `VITE_API_BASE_URL` is unset and a request gets `405`/network failure, or when `cardio_force_static_demo` is set. `Header.tsx` shows a persistent `SYNTHETIC STATIC DEMO MODE` banner.
- **Consequences:** Demo works without a server. The adapter re-implements some backend rules and can drift; it provides no real access control and must never hold real patient data. Setting `VITE_API_BASE_URL` disables it.
