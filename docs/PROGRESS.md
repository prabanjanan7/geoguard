# Progress

| Phase                                   | Status                                                              | Gate evidence                                                                                                                                                                               |
| --------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P0 Scaffold, tooling, CI, version check | **Preview deployed**                                                | Firebase Hosting live at https://geoguard-887f5.web.app/. Frontend and Hosting deploy passed. Backend CI lint failed on `main`; lint fixes are pushed to `fix/backend-lint`, awaiting a PR. |
| P1 Schemas, fixtures, validators        | **Implemented locally**                                             | 10 schema contract tests passed locally; backend CI did not reach type-checking or tests because lint failed.                                                                               |
| P2 Georef                               | **Math implementation present; evaluation blocked on human inputs** | Analytic test cases exist. Accuracy cannot be reported until UAV footage, telemetry and at least 20 real GCPs are supplied.                                                                 |
| P3–P10                                  | Not started                                                         |                                                                                                                                                                                             |

## P0 summary

- Repo layout per master prompt §6. Empty packages for later phases.
- Backend: FastAPI app factory, `/health`, `/config`, env settings, CORS allow-list, generic 500 handler, docs off in production. 6 tests, 100% coverage.
- Frontend: React + Vite + TypeScript preview with landmarks, skip link, keyboard view navigation, backend status, and clearly labeled synthetic scenario panel. Firebase Hosting deploys from GitHub Actions.
- CI: backend lint/type/test (coverage ≥ 80%)/bandit/pip-audit; frontend lint/format/type/test/audit/build; gitleaks; heavy-file guard.
- Deploy config: `render.yaml`, `firebase.json` (cache and security headers), deny-all `firestore.rules`, Firebase Hosting GitHub workflows.

## P1 summary

- Added strict Pydantic contracts for detections, GeoJSON, telemetry, resource inventories, zones, routes, response plans, result envelopes, and CSV exports.
- Added synthetic detection, telemetry, resource, and result fixtures under `data/samples/`.
- Added 10 contract tests for source/class rules, derived anchors, WGS84 geometry, strict fields, CSV shape, and result validation.
- Verification note: the P1 contract tests, Ruff, and mypy pass. The full backend suite stalls at `backend/tests/test_routes.py::test_health_is_ok` in the current Windows execution environment; `scripts/check_all.sh` is unavailable because Bash access is denied. P0 CI remains pending the first GitHub push.

## Human-owned inputs (needed, in order)

| Needed by                | Input                                                                                                    | Notes                                   |
| ------------------------ | -------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| **Before P2 evaluation** | UAV clip + per-frame telemetry + **20+ GCPs**                                                            | Licence of clip must permit public demo |
| P3                       | Detector/segmenter choice and weights; dataset licence checks                                            | See ARCHITECTURE §9                     |
| P5                       | GEE noncommercial registration + service account; `<DEMO_SCENARIO_1..N>` with AOI and dates              | Community tier                          |
| P7                       | Gemini API key; actual free-tier rate limits                                                             |                                         |
| P8                       | Firebase project, App Check provider (reCAPTCHA Enterprise or v3), admin service account; Render service |                                         |
| P9                       | Demo resource inventory (or approve synthetic, flagged)                                                  |                                         |
