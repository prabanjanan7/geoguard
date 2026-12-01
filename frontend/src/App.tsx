import { useEffect, useState } from "react";
import { wakeBackend, type BackendStatus } from "./api/health";

const STATUS_TEXT: Record<BackendStatus, string> = {
  waking: "Waking the live backend (free tier, up to a minute). The demo works without it.",
  online: "Live backend online.",
  offline: "Live backend unavailable. The preloaded demo still works.",
};

export interface AppProps {
  apiBaseUrl?: string;
  probe?: typeof wakeBackend;
}

type View = "Overview" | "Detections" | "Response plan";

/** Submission-ready shell with a clearly labelled, local synthetic sample. */
export default function App({
  apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "",
  probe = wakeBackend,
}: AppProps) {
  const [status, setStatus] = useState<BackendStatus>(apiBaseUrl ? "waking" : "offline");
  const [view, setView] = useState<View>("Overview");
  const [sampleOpen, setSampleOpen] = useState(false);

  useEffect(() => {
    if (!apiBaseUrl) return;
    let active = true;
    probe({ baseUrl: apiBaseUrl }).then((nextStatus) => {
      if (active) setStatus(nextStatus);
    });
    return () => {
      active = false;
    };
  }, [apiBaseUrl, probe]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#workspace-main">
        Skip to main content
      </a>
      <header className="topbar">
        <a className="brand" href="#workspace-main" aria-label="Geoguard home">
          <span className="brand-mark" aria-hidden="true">
            <i />
          </span>
          <span>
            Geoguard
            <small>DISASTER RESPONSE INTELLIGENCE</small>
          </span>
        </a>
        <nav className="top-nav" aria-label="Main navigation">
          {(["Overview", "Detections", "Response plan"] as const).map((item) => (
            <button
              key={item}
              type="button"
              className={view === item ? "nav-item active" : "nav-item"}
              aria-pressed={view === item}
              onClick={() => setView(item)}
            >
              {item}
            </button>
          ))}
        </nav>
        <div className="backend-pill" aria-label={STATUS_TEXT[status]}>
          <span className={`live-dot ${status}`} />{" "}
          <span className="backend-copy">
            {status === "online"
              ? "Backend online"
              : status === "waking"
                ? "Connecting"
                : "Demo mode"}
          </span>
        </div>
      </header>

      <main id="workspace-main" className="workspace">
        <section className="page-heading">
          <div>
            <p className="eyebrow">
              FIELD OPERATIONS <span> / </span> WORKSPACE
            </p>
            <h1>{view === "Overview" ? "Disaster assessment" : view}</h1>
            <p className="subtitle">
              {view === "Overview"
                ? "Turn incoming imagery into a clearer picture of where help is needed."
                : view === "Detections"
                  ? "Review example observations from the synthetic sample."
                  : "Explore the example response workflow and its integration status."}
            </p>
          </div>
          <button
            type="button"
            className="sample-button"
            onClick={() => setSampleOpen((open) => !open)}
            aria-expanded={sampleOpen}
            aria-controls="sample-status"
          >
            <span aria-hidden="true">{sampleOpen ? "✓" : "▶"}</span>
            {sampleOpen ? "Sample assessment loaded" : "Open sample assessment"}
          </button>
        </section>

        <section className="sample-banner" aria-label="Sample data notice">
          <span className="sample-icon" aria-hidden="true">
            i
          </span>
          <p>
            <strong>Sample workspace</strong>
            <span>
              Illustrative synthetic data for product preview. No live incident data or AI analysis
              is being shown.
            </span>
          </p>
          <span className="sample-tag">SYNTHETIC</span>
        </section>

        <p id="sample-status" role="status" className="action-feedback" hidden={!sampleOpen}>
          Sample workspace is ready. All figures and map marks below are illustrative.
        </p>
        <p className="backend-status" role="status" aria-live="polite">
          <span className={`live-dot ${status}`} />
          {STATUS_TEXT[status]}
        </p>

        <section className="metric-grid" aria-label="Sample assessment summary">
          <article className="metric-card">
            <div className="metric-label">
              AREA UNDER REVIEW <span className="metric-icon blue">⌖</span>
            </div>
            <div className="metric-value">
              12.4 <small>km²</small>
            </div>
            <div className="metric-foot">
              Sample area <span>·</span> not geospatially verified
            </div>
          </article>
          <article className="metric-card">
            <div className="metric-label">
              OBSERVATIONS <span className="metric-icon teal">◉</span>
            </div>
            <div className="metric-value">248</div>
            <div className="metric-foot">
              Illustrative detections <span>·</span> synthetic
            </div>
          </article>
          <article className="metric-card">
            <div className="metric-label">
              PRIORITY ZONES <span className="metric-icon amber">△</span>
            </div>
            <div className="metric-value">3</div>
            <div className="metric-foot">
              <span className="priority-dot" />
              Sample priorities <span>·</span> unverified
            </div>
          </article>
          <article className="metric-card">
            <div className="metric-label">
              RESPONSE UNITS <span className="metric-icon violet">↗</span>
            </div>
            <div className="metric-value">6</div>
            <div className="metric-foot">
              Example allocation <span>·</span> no dispatch
            </div>
          </article>
        </section>

        <div className={`content-grid view-${view.toLowerCase().replaceAll(" ", "-")}`}>
          <section className="panel map-panel" aria-labelledby="map-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">SITUATIONAL OVERVIEW</p>
                <h2 id="map-title">Incident area</h2>
              </div>
              <button className="quiet-button" type="button" onClick={() => setView("Detections")}>
                View detections <span aria-hidden="true">→</span>
              </button>
            </div>
            <div
              className="map-frame"
              role="img"
              aria-label="Illustrative, schematic sample map with three priority zones and response markers. Not a real map."
            >
              <div className="map-grid-lines" />
              <svg
                className="map-art"
                viewBox="0 0 760 390"
                preserveAspectRatio="xMidYMid slice"
                aria-hidden="true"
              >
                <path
                  className="water"
                  d="M0 250 C110 212 143 264 230 230S360 163 445 198 586 240 760 162V390H0Z"
                />
                <path
                  className="road road-main"
                  d="M-20 313 C112 278 139 186 273 199S476 283 590 203 688 137 784 125"
                />
                <path
                  className="road road-sub"
                  d="M105 -10 C175 93 238 120 274 199S313 303 396 410M475 -10C434 91 427 144 473 216S590 298 633 410M-20 126C97 138 170 113 254 83S382 36 482 56 640 101 790 42"
                />
                <path className="boundary" d="M159 80 346 54 417 139 380 277 226 302 135 202Z" />
                <circle className="zone zone-high" cx="270" cy="169" r="39" />
                <circle className="zone zone-med" cx="433" cy="229" r="31" />
                <circle className="zone zone-low" cx="523" cy="102" r="25" />
                <g className="map-pin" transform="translate(270 169)">
                  <circle r="12" />
                  <path d="M0-4v8M-4 0h8" />
                </g>
                <g className="map-pin secondary" transform="translate(433 229)">
                  <circle r="10" />
                  <path d="M0-3v6M-3 0h6" />
                </g>
                <g className="map-pin unit" transform="translate(350 248)">
                  <circle r="9" />
                  <path d="m-3 0 2 2 4-5" />
                </g>
              </svg>
              <span className="map-label label-north">
                N <b>↑</b>
              </span>
              <span className="map-label label-a">
                ZONE A <b>HIGH</b>
              </span>
              <span className="map-label label-b">ZONE B</span>
              <span className="map-label label-c">ZONE C</span>
              <span className="map-caption">SCHEMATIC PREVIEW · NOT TO SCALE</span>
            </div>
            <div className="map-legend">
              <span>
                <i className="legend-dot high" />
                High priority
              </span>
              <span>
                <i className="legend-dot medium" />
                Medium
              </span>
              <span>
                <i className="legend-unit">✓</i>Response unit
              </span>
              <span className="map-scale">Sample view · no live map tiles</span>
            </div>
          </section>

          <section className="panel side-panel" aria-labelledby="priority-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">SAMPLE TRIAGE</p>
                <h2 id="priority-title">Priority zones</h2>
              </div>
              <span className="count-badge">03</span>
            </div>
            <div className="zone-list">
              <article className="zone-row">
                <span className="zone-rank red">01</span>
                <div className="zone-info">
                  <h3>
                    Zone A <span className="priority-label high-text">HIGH</span>
                  </h3>
                  <p>Dense settlement · sample estimate</p>
                  <div className="zone-meter">
                    <i style={{ width: "82%" }} />
                  </div>
                </div>
                <strong>82</strong>
              </article>
              <article className="zone-row">
                <span className="zone-rank orange">02</span>
                <div className="zone-info">
                  <h3>
                    Zone B <span className="priority-label med-text">MEDIUM</span>
                  </h3>
                  <p>Road access concern · illustrative</p>
                  <div className="zone-meter">
                    <i style={{ width: "56%" }} />
                  </div>
                </div>
                <strong>56</strong>
              </article>
              <article className="zone-row">
                <span className="zone-rank yellow">03</span>
                <div className="zone-info">
                  <h3>
                    Zone C <span className="priority-label low-text">WATCH</span>
                  </h3>
                  <p>Near water edge · illustrative</p>
                  <div className="zone-meter">
                    <i style={{ width: "31%" }} />
                  </div>
                </div>
                <strong>31</strong>
              </article>
            </div>
            <div className="confidence-note">
              <span aria-hidden="true">ⓘ</span>
              <p>
                Priority scores are placeholders for the interface preview. They are not model
                outputs.
              </p>
            </div>
          </section>

          <section className="panel detections-panel" aria-labelledby="detections-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">SAMPLE OUTPUT</p>
                <h2 id="detections-title">Recent observations</h2>
              </div>
              <button className="quiet-button" type="button" onClick={() => setView("Detections")}>
                All observations <span aria-hidden="true">→</span>
              </button>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th scope="col">OBJECT</th>
                    <th scope="col">ASSESSMENT</th>
                    <th scope="col">SOURCE</th>
                    <th scope="col">STATUS</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>
                      <span className="object-symbol building">▦</span>Building
                    </td>
                    <td>
                      <span className="severity severe">Severe</span>
                    </td>
                    <td>Sample image</td>
                    <td>
                      <span className="table-status">Illustrative</span>
                    </td>
                  </tr>
                  <tr>
                    <td>
                      <span className="object-symbol person">●</span>Person
                    </td>
                    <td>
                      <span className="severity unknown">Unverified</span>
                    </td>
                    <td>Sample image</td>
                    <td>
                      <span className="table-status">Illustrative</span>
                    </td>
                  </tr>
                  <tr>
                    <td>
                      <span className="object-symbol road">━</span>Road segment
                    </td>
                    <td>
                      <span className="severity moderate">Access risk</span>
                    </td>
                    <td>Sample layer</td>
                    <td>
                      <span className="table-status">Illustrative</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel workflow-panel" aria-labelledby="workflow-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">DISASTER RESPONSE PIPELINE</p>
                <h2 id="workflow-title">Assessment stages</h2>
              </div>
              <span className="workflow-tag">PREVIEW</span>
            </div>
            <ol className="workflow-steps">
              <li className="sample">
                <span>1</span>
                <div>
                  <strong>Imagery and telemetry intake</strong>
                  <small>UAV and satellite inputs · sample only</small>
                </div>
              </li>
              <li className="sample">
                <span>2</span>
                <div>
                  <strong>Detection and damage review</strong>
                  <small>Example observations · synthetic</small>
                </div>
              </li>
              <li className="pending">
                <span>3</span>
                <div>
                  <strong>Georeference and map</strong>
                  <small>Math prototype · real GCP evaluation pending</small>
                </div>
              </li>
              <li className="pending">
                <span>4</span>
                <div>
                  <strong>Prioritize impact and access</strong>
                  <small>Spatial and population data not connected</small>
                </div>
              </li>
              <li className="pending">
                <span>5</span>
                <div>
                  <strong>Plan and allocate response</strong>
                  <small>Recommendation and dispatch APIs not connected</small>
                </div>
              </li>
            </ol>
          </section>
        </div>

        <section className="next-step">
          <div>
            <span className="next-icon" aria-hidden="true">
              ↗
            </span>
            <p>
              <strong>Connect your data sources to run a real assessment.</strong>
              <span>
                Backend APIs, imagery and verified reference data are not connected in this preview.
              </span>
            </p>
          </div>
          <button type="button" className="outline-button" onClick={() => setView("Response plan")}>
            Explore workspace <span aria-hidden="true">→</span>
          </button>
        </section>
      </main>
      <footer className="footer">
        <span>
          Geoguard <b>·</b> Assessment workspace preview
        </span>
        <span>Sample data is synthetic and for demonstration only.</span>
        <span>No external map data loaded</span>
      </footer>
    </div>
  );
}
