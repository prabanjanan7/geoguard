# Geoguard

Integrated agentic AI system for disaster damage assessment and emergency response planning (floods, cyclones, earthquakes), aligned with ISRO's Disaster Management Support Programme.

> **Status:** Geoguard is deployed as a frontend preview. The displayed assessment is synthetic; live incident analysis is not connected. See [`docs/PROGRESS.md`](docs/PROGRESS.md).

- Live demo: https://geoguard-887f5.web.app/
- Architecture and data contracts: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (diagram inside)
- Stack verification: [`docs/VERSIONS.md`](docs/VERSIONS.md)

## Planned stack

Google ADK + Gemini API (AI Studio) · Google Earth Engine (noncommercial) · LiteRT.js in the browser · Firebase Spark (Hosting, Firestore, Auth, App Check) · Render free (FastAPI) · Leaflet + OpenStreetMap + Overpass + OSRM · GitHub Actions · Colab.

## Fit to the problem statement

The brief asks for one integrated workflow combining satellite and UAV inputs, object and damage detection, GNSS and camera-based georeferencing, spatial access analysis, coordinated agents, explainable resource recommendations, and exportable map/video results. Geoguard's deployed site is currently a frontend preview, not that complete working system.

| Requirement area                                       | Current state                                                                                            |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| Multi-source imagery, telemetry, maps and resources    | Contracts and synthetic fixtures exist; ingestion providers are not connected.                           |
| Object detection and damage assessment                 | Not implemented; preview observations are illustrative.                                                  |
| UAV georeferencing                                     | Math module and analytic test cases exist; real control-point evaluation is pending human-supplied data. |
| Spatial access, blocked roads and routing              | Not implemented.                                                                                         |
| Coordinating AI agents and explainable recommendations | Not implemented.                                                                                         |
| Map/video views and GeoJSON/CSV exports                | Preview map is schematic; production map, annotated video and export flow are not implemented.           |

Synthetic examples are labeled in the interface and must not be treated as incident assessments or measured model results.

## Run locally

```bash
# Backend (Python 3.11+)
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn backend.main:app --reload          # http://localhost:8000/health

# Frontend (Node 22)
cd frontend && npm ci
echo "VITE_API_BASE_URL=http://localhost:8000" > .env.local
npm run dev                                # http://localhost:5173
```

## Test

```bash
scripts/check_all.sh    # everything CI runs
```

Coverage, georeferencing accuracy and edge benchmark tables are filled from real runs in later phases.

## Licences

Code: Apache-2.0 (see `LICENSE`). Model and dataset licences: see ARCHITECTURE §9 (filled in P3).
