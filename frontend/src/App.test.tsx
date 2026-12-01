import { render, screen } from "@testing-library/react";
import { axe } from "vitest-axe";
import App from "./App";
import { wakeBackend } from "./api/health";

describe("App shell", () => {
  it("shows online status when the probe succeeds", async () => {
    render(<App apiBaseUrl="http://api.test" probe={async () => "online"} />);
    expect(await screen.findByText("Live backend online.")).toBeInTheDocument();
  });

  it("reports offline without an API URL", async () => {
    render(<App apiBaseUrl="" />);
    expect(await screen.findByText(/backend unavailable/i)).toBeInTheDocument();
  });

  it("has landmarks and no axe violations", async () => {
    const { container } = render(<App apiBaseUrl="" />);
    expect(screen.getByRole("banner")).toBeInTheDocument();
    expect(screen.getByRole("main")).toBeInTheDocument();
    const results = await axe(container);
    expect(results.violations).toEqual([]);
  });
});

describe("wakeBackend", () => {
  const sleep = async () => undefined;

  it("retries until the backend answers", async () => {
    let calls = 0;
    const fetchFn = (async () => {
      calls += 1;
      if (calls < 3) throw new Error("cold");
      return new Response("{}", { status: 200 });
    }) as typeof fetch;
    await expect(wakeBackend({ baseUrl: "x", fetchFn, sleep })).resolves.toBe("online");
    expect(calls).toBe(3);
  });

  it("gives up after the attempt limit", async () => {
    const fetchFn = (async () => new Response("", { status: 503 })) as typeof fetch;
    await expect(wakeBackend({ baseUrl: "x", attempts: 2, fetchFn, sleep })).resolves.toBe(
      "offline",
    );
  });
});
