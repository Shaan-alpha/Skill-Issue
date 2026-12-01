import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchOwnAnalysis } from "./own-analysis";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("fetchOwnAnalysis", () => {
  it("maps the viewer's saved analysis of the profile", async () => {
    vi.stubEnv("NEXT_PUBLIC_BACKEND_URL", "https://skillissue.tech/_/backend");
    const fetchMock = vi.fn().mockResolvedValue(
      Response.json({
        id: 7,
        target_login: "Shaan-alpha",
        is_public: true,
        share_slug: "abc123def456",
        badge_enabled: false,
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const own = await fetchOwnAnalysis("shaan-alpha", "si_session=s1; other=x");

    expect(own).toEqual({ id: 7, isPublic: true, shareSlug: "abc123def456", badgeEnabled: false });
    expect(fetchMock.mock.calls[0][0]).toBe(
      "https://skillissue.tech/_/backend/me/analyses/by-target/shaan-alpha",
    );
    expect(fetchMock.mock.calls[0][1].headers.cookie).toBe("si_session=s1; other=x");
  });

  it("is null for a profile the viewer never saved", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("{}", { status: 404 })));

    expect(await fetchOwnAnalysis("octocat", "si_session=s1")).toBeNull();
  });

  it("doesn't ask without a session cookie", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    expect(await fetchOwnAnalysis("octocat", "theme=dark")).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("is null when the backend can't be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));

    expect(await fetchOwnAnalysis("octocat", "si_session=s1")).toBeNull();
  });
});
