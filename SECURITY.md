# Security

## Threat model (summary)
| Asset | Threat | Control |
|---|---|---|
| Gemini / GEE quota | Abuse via public API | App Check, per-IP rate limits, per-job LLM budget, cached demo (P8) |
| Backend availability | Oversized or malformed payloads | Pydantic `extra="forbid"`, body-size and detection-count caps, AOI cap |
| Secrets | Leak via repo | Env vars only, `.env` ignored, gitleaks in CI |
| Firestore | Unauthorised writes | Deny-all rules; backend uses Admin SDK |
| Users | XSS via rendered strings | React escaping; no `dangerouslySetInnerHTML`; sanitise LLM text |
| Error details | Information disclosure | Generic 500 responses; docs disabled in production |

## Data handling
- Uploaded video is processed **in the browser** and never sent to the backend. Only detections and telemetry are sent.
- **Free-tier notice:** content sent to the Gemini API free tier may be used by the provider to improve products. Use demo or non-sensitive imagery only.

## Reporting
Report vulnerabilities to `<SECURITY_CONTACT>` (TODO(human)). Do not open public issues for security reports.
