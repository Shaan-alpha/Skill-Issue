import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { NEUTRAL_BADGE_SVG } from "@/lib/badge";

import { GET } from "./route";

const call = (file: string) =>
  GET(new Request(`https://skillissue.tech/badge/${file}`), {
    params: Promise.resolve({ file }),
  });

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_BACKEND_URL", "https://skillissue.tech/_/backend");
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("GET /badge/<login>.svg", () => {
  // In production the backend answers through Vercel's edge, which keeps any
  // Vercel-CDN-Cache-Control for itself: the lifetime arrives in its own header.
  it("caches the backend's badge on the CDN for the lifetime the backend names", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response("<svg>data</svg>", {
        status: 200,
        headers: {
          "Content-Type": "image/svg+xml",
          "Cache-Control": "max-age=300",
          "X-Badge-CDN-Max-Age": "600",
        },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const r = await call("Shaan-alpha.svg");

    expect(fetchMock.mock.calls[0][0]).toMatch(
      /^https:\/\/skillissue\.tech\/_\/backend\/badge\/Shaan-alpha\.svg\?fresh=\d+$/,
    );
    expect(r.status).toBe(200);
    expect(await r.text()).toBe("<svg>data</svg>");
    expect(r.headers.get("content-type")).toBe("image/svg+xml");
    expect(r.headers.get("cache-control")).toBe("max-age=300");
    expect(r.headers.get("vercel-cdn-cache-control")).toBe("max-age=600");
    expect(r.headers.get("x-badge-cdn-max-age")).toBeNull();
  });

  it("leaves the CDN out when the backend names no lifetime", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("<svg>neutral</svg>", {
          status: 200,
          headers: { "Content-Type": "image/svg+xml", "Cache-Control": "no-store" },
        }),
      ),
    );

    const r = await call("Shaan-alpha.svg");

    expect(r.headers.get("cache-control")).toBe("no-store");
    expect(r.headers.get("vercel-cdn-cache-control")).toBeNull();
  });

  it("answers with the neutral badge, never cached, when the backend errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("oops", { status: 500 })));

    const r = await call("Shaan-alpha.svg");

    expect(r.status).toBe(200);
    expect(await r.text()).toBe(NEUTRAL_BADGE_SVG);
    expect(r.headers.get("content-type")).toBe("image/svg+xml");
    expect(r.headers.get("cache-control")).toBe("no-store");
    expect(r.headers.get("vercel-cdn-cache-control")).toBeNull();
  });

  it("answers with the neutral badge when the backend can't be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));

    const r = await call("Shaan-alpha.svg");

    expect(await r.text()).toBe(NEUTRAL_BADGE_SVG);
    expect(r.headers.get("cache-control")).toBe("no-store");
  });

  it("is not a badge without .svg", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    const r = await call("octocat.png");

    expect(r.status).toBe(404);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
