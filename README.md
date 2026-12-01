# `<PROJECT_NAME>`

Integrated agentic AI system for disaster damage assessment and emergency response planning (floods, cyclones, earthquakes), aligned with ISRO's Disaster Management Support Programme.

> **Status:** Phase 0 (scaffold). See [`docs/PROGRESS.md`](docs/PROGRESS.md).

- Live demo: `<LIVE_URL>`
- Architecture and data contracts: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (diagram inside)
- Stack verification: [`docs/VERSIONS.md`](docs/VERSIONS.md)

## Free stack
Google ADK + Gemini API (AI Studio) · Google Earth Engine (noncommercial) · LiteRT.js in the browser · Firebase Spark (Hosting, Firestore, Auth, App Check) · Render free (FastAPI) · Leaflet + OpenStreetMap + Overpass + OSRM · GitHub Actions · Colab.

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
