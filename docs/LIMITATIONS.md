# Limitations

Updated each phase. Numbers are measured or cited, never guessed.

## Platform (free tier)
- Backend on Render free: 512 MB RAM, 0.1 CPU, sleeps after 15 idle minutes, cold start about one minute, may restart at any time. Jobs in flight are lost on restart (`instance_restarted`).
- Firebase Hosting (Spark): 360 MB/day transfer. Large assets are served from Hugging Face.
- Earth Engine Community tier: 150 EECU-hours/month. Demo scenarios are precomputed.
- Gemini free tier: low rate limits; content may be used by the provider. Deterministic template rationales are used when unavailable.

## Data and models
- Sentinel-2 is multispectral, not hyperspectral.
- Sentinel-1/2 (10 m) cannot detect people, vehicles or single buildings. Satellite output is zone-level polygons only.
- Classes the chosen model cannot detect are reported as unavailable (filled in P3).

## Accuracy
- Georeferencing accuracy depends on telemetry quality and is reported against real GCPs only (P2/D8).
