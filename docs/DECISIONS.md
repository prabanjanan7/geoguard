# Decisions

| # | Date | Decision | Why |
|---|---|---|---|
| D-001 | 2026-12-01 | `docs/ARCHITECTURE.md` v3 replaces v2 entirely | v2 still described Cloud Run, Cloud Storage, Maps and ffmpeg. One authoritative file stops the agent mixing stacks. |
| D-002 | 2026-12-01 | Repo licence Apache-2.0 | Matches Apache-2.0 model architectures and LiteRT; explicit patent grant. Non-commercial dataset weights ship separately with their own notice. |
| D-003 | 2026-12-01 | ADK `Workflow` instead of `SequentialAgent` | `SequentialAgent` is deprecated in ADK 2.15. `Workflow` accepts Python callables as nodes, which fits "functions compute, LLM explains". |
| D-004 | 2026-12-01 | Function node before each LLM node; LLM returns text fields only | Gemini never produces numbers; at most 5 LLM calls per job on a free key; deterministic tests. |
| D-005 | 2026-12-01 | Area classes (`road`, `flooded_area`) as polygons/lines, not boxes | Box detectors trained on COCO/VisDrone do not produce these. Segmentation or satellite layers do. |
| D-006 | 2026-12-01 | DEM precomputed per AOI to `.npz`, sampled with numpy | Per-point GEE calls are too slow (up to 10 per detection). rasterio/GDAL are too heavy for 512 MB / 0.1 CPU. |
| D-007 | 2026-12-01 | Population normalised by job max, not min-max | Min-max forces the smallest zone to 0 even when it has people. |
| D-008 | 2026-12-01 | `access_penalty` = 1 if unreachable, else blend of blocked-edge fraction and detour | Previously undefined. Both inputs come from the routing graph we already build. |
| D-009 | 2026-12-01 | ESLint pinned to 9 | `eslint-plugin-jsx-a11y` 6.10.2 does not support ESLint 10. Accessibility linting is a judging criterion. |
| D-010 | 2026-12-01 | Secret scan via gitleaks Docker image | The gitleaks GitHub Action needs a licence on org accounts. The image is free. |
| D-011 | 2026-12-01 | Runtime deps added per phase, not up front | Keeps CI fast, pip-audit surface small, cold start low until each is needed. |
| D-012 | 2026-12-01 | `create_app(settings)` binds the `get_settings` dependency | A P0 test showed routes ignored injected settings. Fixed so tests and app use one config. |
| D-013 | 2026-12-01 | P1 contracts use strict Pydantic models; detection anchors derive from class | One validated contract prevents extra fields and inconsistent source, geometry, or bbox combinations. Synthetic fixtures stay visibly labelled. |
