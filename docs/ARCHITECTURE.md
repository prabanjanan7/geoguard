# Architecture and Data Contracts (v3)

Geoguard is an integrated agentic disaster assessment system. One pipeline, one schema.
CRS everywhere: WGS84 (EPSG:4326). GeoJSON order: `[lon, lat]`.

v3 supersedes v2 completely. It merges v2's contracts with the free-stack
deltas from the master prompt (§3.1), plus review fixes. **If this file and
the master prompt disagree, this file wins on schemas and formulas; the master
prompt wins on process (phases, gates, rules).**

Verified 2026-12-01 against live docs (see `docs/VERSIONS.md`).

## 0. Design decisions

| Issue | Decision |
|---|---|
| Free only | Render free backend, Firebase Spark (Hosting, Firestore, Auth, App Check). No Cloud Run, no Cloud Storage (not available on Spark), no Maps Platform APIs. |
| Heavy compute on a 512 MB / 0.1 CPU backend | Vision runs in the browser (LiteRT.js). Backend receives detections, never raw video. No torch/TF/rasterio/GDAL on backend. |
| Google Routes cannot avoid flood polygons | Own routing graph: OSM roads (Overpass) + `networkx`. Remove edges intersecting blocked/flooded geometry. OSRM public server for fallback ETA only. "Open in Google Maps" deep link for navigation. |
| Edge deliverable | INT8 `.tflite` in browser via `@litertjs/core`, WebGPU with Wasm (XNNPack) fallback. Benchmark panel with real numbers. |
| Off-the-shelf detectors lack disaster classes | Split by geometry type (see §3.2): boxes for discrete objects, polygons for areas. Area classes come from a segmentation model or the satellite layer, not from a box detector. |
| Altitude ambiguous | Telemetry carries `agl_m` and optional `msl_m`. Ground height from a **precomputed SRTM tile** per AOI, sampled with numpy. |
| Bbox centre misplaces tall objects | Anchor chosen per class by a validator (§3.2), never by a blanket default. |
| Camera model | Intrinsics, Brown-Conrady distortion, fixed Euler convention, gimbal attitude, time offset. |
| Satellite resolution | Satellite yields polygons only: flood extent, change zones. Never people or vehicles. |
| Hyperspectral claim | Sentinel-2 is multispectral. Stated plainly. Optional true hyperspectral sample (PRISMA/EnMAP) only if licence verified. |
| AGPL conflict | No Ultralytics YOLO. Apache-2.0 architectures only (SSD-MobileNet, EfficientDet-Lite, or a small segmentation net). Repo licence Apache-2.0. |
| Non-commercial datasets | Weights trained on NC data (e.g. xBD, licence to verify) are shipped separately with their own licence notice, never relicensed under Apache-2.0. |
| Duplicate counts | Tracker assigns `track_id`. Dedup by track plus geo-proximity. |
| LLM doing numerics | Agents are a `Workflow` that alternates deterministic function nodes and LLM nodes. Functions compute every number; LLM writes only `rationale`/`explanation` text. Schema-validated. Template fallback when Gemini is unavailable. |
| Sync processing | `BackgroundTasks` job, status polling. State `instance_restarted` when Render recycles mid-job. |
| Demo fragility | Precomputed demo result served statically from Hosting. Works with backend asleep and zero Gemini quota. |
| Weak benchmark | Real surveyed or map-verified GCPs, 20+, held out from tuning. Mean, RMSE, max, per source. Acquired **before P2**. |
| Quota abuse | App Check, per-IP rate limits, per-job LLM call budget, LLM result cache, body-size caps. |

## 1. Architecture

```mermaid
flowchart TD
  subgraph Browser["Browser · Firebase Hosting (Spark)"]
    UI[React UI: video + canvas overlay, Leaflet map, trace, exports]
    EDGE[LiteRT.js INT8 detector + damage classifier<br/>Web Worker · WebGPU → Wasm]
    DEMO[(Static demo result JSON)]
    UI --> EDGE
    UI --> DEMO
  end
  EDGE -- "detections + telemetry · POST /jobs · App Check" --> API
  subgraph Render["Render free · FastAPI (512 MB)"]
    API[API: validation, rate limit, jobs]
    GEO[Georef: DEM ray-ground] --> TRK[Track + dedup] --> ZON[Zoning]
    API --> GEO
    ZON --> WF
    subgraph WF["ADK Workflow"]
      direction LR
      F1[fn: frame stats] --> A1[Interpret]
      A1 --> F2[fn: damage stats] --> A2[Damage]
      A2 --> F3[fn: graph + blocked edges] --> A3[Spatial]
      A3 --> F4[fn: score_zones] --> A4[Prioritise]
      A4 --> F5[fn: allocate + route] --> A5[Plan]
    end
  end
  WF --> FS[(Firestore: status, zones, plans, trace)]
  API -- "result envelope" --> UI
  subgraph Data["Free data sources (precomputed into demo cache)"]
    GEE[Earth Engine: S1 SAR, S2, SRTM, JRC water]
    OSM[Overpass: roads, facilities]
    POP[WorldPop / GHSL]
    OSRM[OSRM public: fallback ETA]
  end
  Data --> Render
```

## 2. Request flow

1. Browser runs detector on video frames (every Nth frame, Web Worker).
2. `POST /jobs` with detections, telemetry and scenario ID or custom AOI. Returns `job_id`.
3. Background task: georef → track/dedup → zoning → Workflow (5 function+agent pairs).
4. Firestore updated: `queued`, `running`, `done`, `failed`, `instance_restarted`. Throttled writes.
5. Browser polls `GET /jobs/{id}`, receives the result envelope (§3.10), renders.
6. `GET /demo` (or the static file) returns the cached envelope. Never calls Gemini or GEE.

## 3. Data contracts

### 3.1 Telemetry (per frame)

Unchanged from v2:

```json
{
  "frame_index": 120,
  "timestamp": "2026-11-20T10:15:04.120Z",
  "time_offset_s": 0.0,
  "uav": {"lat": 13.0827, "lon": 80.2707, "agl_m": 95.0, "msl_m": 102.4},
  "attitude": {
    "roll_deg": 1.2, "pitch_deg": -62.5, "yaw_deg": 214.0,
    "frame": "gimbal", "convention": "NED_ZYX_intrinsic",
    "yaw_reference": "true_north", "pitch_zero": "horizon"
  },
  "camera": {
    "focal_px": [1450.0, 1450.0],
    "principal_point_px": [960.0, 540.0],
    "image_size_px": [1920, 1080],
    "distortion": {"model": "brown_conrady", "k1": 0, "k2": 0, "p1": 0, "p2": 0, "k3": 0}
  }
}
```

### 3.2 Detection record (core contract)

```json
{
  "id": "det_000341",
  "track_id": "trk_0087",
  "object_class": "building",
  "bounding_box": {"x_min": 412, "y_min": 288, "x_max": 530, "y_max": 391},
  "anchor": "bottom_center",
  "confidence": 0.91,
  "geometry": {"type": "Point", "coordinates": [80.27112, 13.08301]},
  "timestamp": "2026-11-20T10:15:04.120Z",
  "frame_index": 120,
  "source": "uav",
  "damage_level": "severe",
  "damage_confidence": 0.84,
  "georef_error_est_m": 6.0,
  "provenance": {"model_id": "det-ssd-mbv2", "model_version": "0.1.0", "damage_source": "classifier"},
  "synthetic": false
}
```

Enums:
- `object_class`: `person`, `vehicle`, `building`, `road`, `flooded_area`, `debris`, `facility`.
- `source`: `uav`, `satellite_optical`, `satellite_sar`.
- `damage_level`: `none`, `minor`, `moderate`, `severe`, `destroyed`. Only for `building`, `road`, `facility`. Else `null`.
- `provenance.damage_source`: `classifier`, `gemini_estimate`, `sar_change`, `none`.

Class geometry rules (**new in v3**):

| Class | Geometry | How produced | Anchor |
|---|---|---|---|
| `person`, `vehicle`, `building`, `facility` | Point (from bbox) | UAV box detector | `bottom_center` |
| `debris` | Point (from bbox) | UAV box detector | `center` |
| `road` | LineString or Polygon | UAV segmentation, or OSM segment tagged by satellite/UAV evidence | `center` (centroid for CSV) |
| `flooded_area` | Polygon | UAV segmentation or satellite SAR | `center` (centroid for CSV) |

- The `anchor` is **set by a validator from `object_class`**, not by the caller.
- UAV `person`/`vehicle`/`building`/`facility`/`debris` require `bounding_box`. UAV `road`/`flooded_area` may carry the mask's bounding box. Satellite records never need one.
- Satellite sources: `flooded_area`, `building` (zone-level change), `road` (segment-level). Never `person`, `vehicle`, `debris`.
- If the chosen model cannot produce a class, the UI and README say so ("class not detected by current model"). The class is never faked.

### 3.3 GeoJSON feature (RFC 7946)

```json
{
  "type": "Feature",
  "geometry": {"type": "Point", "coordinates": [80.27112, 13.08301]},
  "properties": {
    "id": "det_000341", "track_id": "trk_0087", "object_class": "building",
    "bounding_box": {"x_min": 412, "y_min": 288, "x_max": 530, "y_max": 391},
    "timestamp": "2026-11-20T10:15:04.120Z", "source": "uav",
    "damage_level": "severe", "confidence": 0.91, "synthetic": false
  }
}
```

`FeatureCollection` top level. Uses the same `bounding_box` shape as JSON and CSV.

### 3.4 CSV columns (exact)

```
id,track_id,object_class,x_min,y_min,x_max,y_max,lat,lon,timestamp,source,damage_level,confidence,crs
```

`crs` is always `EPSG:4326`. For LineString/Polygon, `lat,lon` is the centroid; the full geometry is only in GeoJSON. Empty cells for null values. `synthetic` is not a CSV column; synthetic exports are named `*_synthetic.csv`.

### 3.5 Resource inventory (input)

```json
{
  "resource_id": "res_boat_01",
  "resource_type": "rescue_team | boat | ambulance | medical_kit | food_pack | water_pack | heavy_machinery",
  "quantity_available": 5,
  "origin": {"name": "Depot B", "lat": 13.05, "lon": 80.25},
  "vehicle_class": "light | heavy | boat | air | none",
  "capacity_per_unit": 10
}
```

`vehicle_class: none` applies to supplies carried by another resource.

### 3.6 Zone (tool output; agent writes `rationale` only)

```json
{
  "zone_id": "z_03",
  "geometry": {"type": "Polygon", "coordinates": [[[80.27,13.08],[80.28,13.08],[80.28,13.09],[80.27,13.09],[80.27,13.08]]]},
  "n_buildings_assessed": 42,
  "damage_index": 0.74,
  "population_est": 1200,
  "population_norm": 0.61,
  "flood_fraction": 0.35,
  "blocked_edge_fraction": 0.40,
  "detour_ratio": 1.6,
  "reachable_by_road": true,
  "access_penalty": 0.5,
  "severity_score": 0.71,
  "priority_rank": 1,
  "road_status": "open | partially_blocked | blocked",
  "evidence_flags": ["low_building_count"],
  "nearest_facilities": [{"name": "Govt General Hospital", "type": "hospital", "route_distance_m": 2400}],
  "rationale": "Plain-language explanation written from the numbers above."
}
```

### 3.7 Response plan

```json
{
  "zone_id": "z_03",
  "allocations": [
    {"resource_type": "rescue_team", "quantity": 2, "origin": "Depot B", "reason": "rank 1; 1200 people; 35% flooded"},
    {"resource_type": "boat", "quantity": 3, "origin": "Depot B", "reason": "road_status blocked → boat"}
  ],
  "route": {
    "origin": {"lat": 13.05, "lon": 80.25},
    "destination": {"lat": 13.0827, "lon": 80.2707},
    "status": "ok | no_road_path",
    "distance_m": 6400,
    "eta_s": 1100,
    "geometry": {"type": "LineString", "coordinates": []},
    "avoids_blocked_edges": true,
    "blocked_edges_removed": 14,
    "computed_by": "osm_graph",
    "eta_source": "osm_graph_speed_model | osrm_fallback | none",
    "google_maps_url": "https://www.google.com/maps/dir/?api=1&origin=13.05,80.25&destination=13.0827,80.2707&travelmode=driving"
  },
  "explanation": "Why these resources and this route.",
  "llm_used": true
}
```

If `status` is `no_road_path`, then `distance_m`, `eta_s` and `geometry` are null, and the allocator proposes boat, air, or the nearest reachable point.

### 3.8 Georeferencing evaluation

As in v2, plus `synthetic: bool`. Synthetic vectors never fill this object.

### 3.9 Edge benchmark

```json
{
  "model": "TODO(human)", "format": "int8_tflite",
  "runtime": "litertjs", "accelerator": "webgpu | wasm",
  "device": "browser UA string", "latency_ms": null, "fps": null,
  "size_mb": null, "map_fp32": null, "map_int8": null
}
```

Nulls until real runs. Never zeros used as placeholders.

### 3.10 Result envelope

```json
{
  "job_id": "...", "scenario_id": "...", "synthetic": false,
  "status": "done", "sources": [{"name": "Sentinel-1 GRD", "date": "...", "licence": "..."}],
  "detections_geojson": {"type": "FeatureCollection", "features": []},
  "zones": [], "plans": [], "trace": [],
  "georef_eval": null, "edge_benchmark": null,
  "versions": {"api": "...", "model": "...", "llm": "..."}
}
```

Trace entry: `{agent, step, reasoning, tools_called[], llm_used, timestamp}`.

## 4. Scoring (deterministic, configurable)

All weights and thresholds live in `backend/scoring/config.py`.

```
damage_index = Σ weight[level] · share_of_buildings[level]
  weight: none 0, minor 0.25, moderate 0.5, severe 0.75, destroyed 1.0
  share computed over deduplicated buildings with a damage_level in the zone.
  If n_buildings_assessed < MIN_BUILDINGS (default 3): damage_index = 0 and
  flag "low_building_count".

population_norm = population_est / max(population_est over zones in this job)
  (0 if the max is 0). Max-normalisation, so the smallest zone is not forced to 0.

flood_fraction = area(zone ∩ flood polygons) / area(zone), equal-area projection.

blocked_edge_fraction = removed edge length / total edge length, for road edges
  within the zone buffered by ZONE_ACCESS_BUFFER_M (default 250 m).

detour_ratio = shortest route length after edge removal /
               shortest route length before, nearest depot → zone centroid.

access_penalty = 1.0                                   if not reachable_by_road
               = clamp( 0.5 · blocked_edge_fraction
                      + 0.5 · clamp(detour_ratio − 1, 0, 1), 0, 1)   otherwise

severity_score = 0.40 · damage_index + 0.25 · population_norm
               + 0.20 · flood_fraction + 0.15 · access_penalty
```

Rank by `severity_score`, descending. Ties are broken by `population_est`, then by `zone_id`. Gemini receives these numbers and returns `rationale`. It never computes them.

`road_status`: `blocked` if not reachable by road; `partially_blocked` if blocked_edge_fraction > 0; `open` otherwise.

Population source: WorldPop 100 m or GHSL. Record the year and licence in `sources`.

## 5. Georeferencing spec

1. Anchor pixel per §3.2.
2. Undistort (Brown-Conrady, iterative). `d_c = K⁻¹ [u v 1]ᵀ`. Camera axes are x right, y down, z forward.
3. Rotate to local NED with the `NED_ZYX_intrinsic` convention: yaw from true north, pitch 0 at horizon, nadir −90. Camera-to-gimbal mount offsets come from config.
4. UAV MSL height: `msl_m`, else `agl_m` plus DEM at the UAV position.
5. Ray-terrain: iterate until ray altitude equals DEM height (0.1 m tolerance, at most 10 iterations). Reject rays at or above the horizon. Cap range at `MAX_RANGE_M`.
6. **DEM access:** `scripts/build_demo_cache.py` exports an SRTM tile per AOI (GeoTIFF, then numpy `.npz` with an affine transform). Runtime uses bilinear sampling in numpy. No network calls per detection. No rasterio/GDAL on the backend.
7. Local offsets to lat/lon via `pyproj.Geod` forward.
8. `georef_error_est_m` from a documented budget: attitude error × slant range, plus GNSS error, plus DEM vertical error ÷ tan(grazing angle).

The required analytic tests are listed in master prompt §8.3. Synthetic tests prove the maths only.

## 6. Agent pipeline (ADK 2.x `Workflow`)

ADK 2.15: `SequentialAgent` is deprecated in favour of `Workflow`, a graph whose nodes may be plain Python callables or agents. We alternate:

| Step | Function node (deterministic) | LLM node (`Agent`) | State key |
|---|---|---|---|
| 1 | frame sampler, detection stats | Image Interpretation: scene, hazards, uncertainty | `scene_summary` |
| 2 | damage stats per zone (classifier ∪ SAR ∪ flood) | Damage Analysis: explain | `damage_summary` |
| 3 | graph build, blocked-edge removal, facility distances | Spatial Reasoning: explain access | `accessibility` |
| 4 | `score_zones` (§4) | Prioritisation: rationale per zone | `ranked_zones` |
| 5 | allocator + router | Response Planning: explanation per plan | `response_plans` |

Rules:
- LLM nodes see the function outputs and return only text fields, with an `output_schema` that holds text only. Numbers are merged back from the function output by ID, never taken from the LLM.
- Each LLM node: one retry on invalid output, then a template rationale with `llm_used: false`.
- LLM results are cached by hash of the inputs. Each job has a call budget (default 5, one per agent).
- Fallback model on 429. Model IDs come from env.

## 7. Pydantic models

Implemented in P1 under `backend/schemas/`, from v2 §7 with these changes:
- `Anchor` set by a validator from `object_class` (§3.2).
- `DAMAGE_CLASSES = {building, road, facility}`.
- `SATELLITE_FORBIDDEN = {person, vehicle, debris}`.
- The bbox-required rule follows the §3.2 table.
- `Geometry` validated per type (Point: 2 numbers; LineString: ≥2 positions; Polygon: closed rings of ≥4 positions). Lon in [−180, 180], lat in [−90, 90].
- `Provenance`, `synthetic`, `ResultEnvelope`, `JobStatus` (5 states), `RouteStatus`, `EtaSource` enums.
- Every model uses `extra="forbid"`.

## 8. Security and abuse controls

- All payloads go through Pydantic with `extra="forbid"`. Body-size limit. Max detections per job. Max AOI km².
- CORS: Firebase Hosting origins only. App Check token verified per request (debug token in dev/CI only).
- Per-IP rate limits. Per-job LLM budget. Daily cap per IP.
- No secrets in repo. Env vars on Render. Secret scan in CI.
- Firestore rules: public read on demo docs only; all client writes denied.
- Free-tier Gemini content may be used by the provider. Send demo or non-sensitive imagery only (stated in SECURITY.md).
- Generic error messages. No stack traces to clients.

## 9. Datasets and licences (verify before use; record in README)

| Dataset | Use | Licence status |
|---|---|---|
| xBD | Building damage classifier | TODO(human): verify. Reported as non-commercial; ship derived weights separately if so. |
| FloodNet | UAV flood segmentation / classes | TODO(human): verify |
| RescueNet | UAV damage segmentation | TODO(human): verify |
| VisDrone | Person/vehicle detection from UAV | TODO(human): verify |
| Sentinel-1/2 (Copernicus) | SAR flood, optical swipe | Free and open; cite |
| SRTM | DEM | Public domain (NASA/USGS); cite |
| JRC Global Surface Water | Permanent water mask | TODO: verify licence text |
| WorldPop / GHSL | Population | TODO: verify licence and year |
| OpenStreetMap | Roads, facilities | ODbL; attribution required |

## 10. Build order

See master prompt §17 (P0–P10). One added human pre-requisite: **UAV clip + telemetry + 20+ GCPs must be in hand before P2 starts.**
