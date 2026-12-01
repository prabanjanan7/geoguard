# Stack verification report (P0)

Checked 2026-12-01 against official docs and package registries.

## Owner notes vs reality

| Item | Owner note | Verified | Status |
|---|---|---|---|
| google-adk | `>=2.15.0` | 2.15.1 latest on PyPI; requires **Python 3.11+** | OK. Pin `2.15.1` (added in P7). |
| ADK orchestration | `SequentialAgent` | Still importable but **emits DeprecationWarning: "deprecated in favor of Workflow"** | **Mismatch.** Use `google.adk.Workflow` (graph; nodes can be Python callables or agents). Architecture v3 §6 updated. |
| ADK tools + `output_schema` | Assumed conflict (review) | `LlmAgent(tools=[...], output_schema=...)` constructs without error in 2.15.1 | OK. Design still keeps numbers in function nodes to save quota. Runtime behaviour re-checked in P7. |
| Gemini primary | `gemini-3.8-flash` | Listed as stable on ai.google.dev models page | OK |
| Gemini fallback | `gemini-3.5-flash-lite` | Listed as stable | OK |
| Gemini free-tier RPM/RPD | not stated | Not verified here: varies by model and account; read from AI Studio rate-limit page | TODO(human): record actual limits for your key |
| LiteRT.js | `@litertjs/core` v2.6+ | 2.6.0 latest on npm. API: `loadLiteRt(wasmPath)`, `loadAndCompile(url, {accelerator: 'webgpu' \| 'wasm' \| 'webnn'})`. Only CPU fallback supported in an accelerator list. | OK. Added in P3. |
| Render free | 512 MB, sleeps 15 min, ~1 min cold start | 512 MB RAM / 0.1 CPU; spins down after 15 idle min; ~1 min spin-up; 750 instance-hours/month per workspace; ephemeral disk; may restart any time | OK. Note **0.1 CPU**: keep request-path compute tiny. |
| Firebase Spark: Cloud Storage | "verify" | Spark pricing table lists Storage as **not applicable** on Spark | **Not available.** Confirms v3 removal. |
| Firebase Spark: Hosting | not stated | 10 GB storage, **360 MB/day transfer** | Tight: ~5 MB per visit ≈ 70 visits/day. Host model + video on Hugging Face. |
| Firebase Spark: Firestore | not stated | 1 GiB stored, 50K reads/day, 20K writes/day, 20K deletes/day | OK with throttled status writes. |
| Earth Engine | noncommercial | **Community tier: 150 EECU-hours/month, no billing required**. Contributor tier (1,000 h) needs a billing account, so it is excluded. | OK. Precompute demo scenarios. |
| OSRM public server / Overpass | fair use | Not re-verified in P0 | Check in P6. |
| pyproj | Geodesic forward/inverse calculations | `Geod.fwd` / `Geod.inv` verified against the official API. PyPI 3.8.0 requires Python 3.12; pinned 3.7.2 supports the project's Python 3.11 minimum. | Added in P2. |

## Pinned toolchain

Python (CI 3.12, Render 3.12.8, local tested 3.13): fastapi 0.165.0, uvicorn 0.55.0, pydantic 2.14.4, pydantic-settings 2.16.3, pyproj 3.7.2, pytest 9.2.0, ruff 0.17.6, black 26.10.1, mypy 2.4.1, bandit 1.9.4.

Node 22: react 19.3.1, vite 8.4.0, typescript 6.0.3, vitest 5.1.2, eslint **9.39.5** (held at 9: `eslint-plugin-jsx-a11y` 6.10.2 does not yet accept ESLint 10), typescript-eslint 8.74.0, prettier 3.10.1. Exact pins in `frontend/package.json` and lockfile.

## Memory budget (Render 512 MB)

Measured peak RSS after cumulative imports (`scripts/measure_rss.py`, Python 3.13, Linux):

| After import | Peak RSS |
|---|---|
| baseline interpreter | 11 MB |
| `backend.main` (FastAPI app, P0) | 44–49 MB |
| + `google.adk.sessions` | 66 MB |
| + numpy | 88 MB |
| + shapely, pyproj | 102 MB |
| + networkx | 117 MB |
| ADK `LlmAgent` + `SequentialAgent` constructed (separate run) | 99 MB |

Import cost is fine. The real risk is runtime data: the OSM graph and DEM arrays. Cap graph nodes per AOI (P6) and re-measure with a demo AOI loaded. `earthengine-api` and `firebase-admin` are not measured yet (P5, P8).
