/** Backend wake-up probe. The Render free instance sleeps after 15 idle minutes. */

export type BackendStatus = "waking" | "online" | "offline";

export interface WakeOptions {
  /** Base URL of the API, without trailing slash. */
  baseUrl: string;
  /** Total attempts before giving up. */
  attempts?: number;
  /** Delay between attempts in milliseconds. */
  delayMs?: number;
  /** Injected for tests. */
  fetchFn?: typeof fetch;
  /** Injected for tests. */
  sleep?: (ms: number) => Promise<void>;
}

const defaultSleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

/**
 * Ping `/health` until it answers or attempts run out.
 * Cold starts take about a minute, so defaults cover ~90 s.
 * @returns "online" if any attempt succeeded, otherwise "offline".
 */
export async function wakeBackend({
  baseUrl,
  attempts = 18,
  delayMs = 5000,
  fetchFn = fetch,
  sleep = defaultSleep,
}: WakeOptions): Promise<Exclude<BackendStatus, "waking">> {
  for (let i = 0; i < attempts; i += 1) {
    try {
      const res = await fetchFn(`${baseUrl}/health`, { cache: "no-store" });
      if (res.ok) return "online";
    } catch {
      // Network error while the instance spins up; retry.
    }
    if (i < attempts - 1) await sleep(delayMs);
  }
  return "offline";
}
