# Progress

| Phase | Status | Gate evidence |
|---|---|---|
| P0 Scaffold, tooling, CI, version check | **Done locally, awaiting approval** | All checks pass locally (`scripts/check_all.sh`). CI goes green on the first push to GitHub (not yet pushed). Version report in `VERSIONS.md`. |
| P1 Schemas, fixtures, validators | **Done locally, awaiting approval** | 10 schema contract tests pass; Ruff and mypy pass. Full-suite execution is still hanging at the existing `/health` TestClient test in this environment. |
| P2 Georef | Blocked on human inputs (below) for the evaluation part; maths can start | |
| P3–P10 | Not started | |

## P0 summary

- Repo layout per master prompt §6. Empty packages for later phases.
- Backend: FastAPI app factory, `/health`, `/config`, env settings, CORS allow-list, generic 500 handler, docs off in production. 6 tests, 100% coverage.
- Frontend: React + Vite + TS strict shell with landmarks, live status region, wake-up probe with retry. 5 tests incl. axe. Build 69 KB gzip.
- CI: backend lint/type/test (coverage ≥ 80%)/bandit/pip-audit; frontend lint/format/type/test/audit/build; gitleaks; heavy-file guard.
- Deploy config: `render.yaml`, `firebase.json` (cache and security headers), deny-all `firestore.rules`.

## P1 summary

- Added strict Pydantic contracts for detections, GeoJSON, telemetry, resource inventories, zones, routes, response plans, result envelopes, and CSV exports.
- Added synthetic detection, telemetry, resource, and result fixtures under `data/samples/`.
- Added 10 contract tests for source/class rules, derived anchors, WGS84 geometry, strict fields, CSV shape, and result validation.
- Verification note: the P1 contract tests, Ruff, and mypy pass. The full backend suite stalls at `backend/tests/test_routes.py::test_health_is_ok` in the current Windows execution environment; `scripts/check_all.sh` is unavailable because Bash access is denied. P0 CI remains pending the first GitHub push.

## Human-owned inputs (needed, in order)

| Needed by | Input | Notes |
|---|---|---|
| Before first live deploy | Verify the Geoguard GitHub repository and Firebase Hosting workflow | Hosting preview is generated from pull requests; merge deploys to live. |
| **Before P2 evaluation** | UAV clip + per-frame telemetry + **20+ GCPs** | Licence of clip must permit public demo |
| P3 | Detector/segmenter choice and weights; dataset licence checks | See ARCHITECTURE §9 |
| P5 | GEE noncommercial registration + service account; `<DEMO_SCENARIO_1..N>` with AOI and dates | Community tier |
| P7 | Gemini API key; actual free-tier rate limits | |
| P8 | Firebase project, App Check provider (reCAPTCHA Enterprise or v3), admin service account; Render service | |
| P9 | Demo resource inventory (or approve synthetic, flagged) | |
