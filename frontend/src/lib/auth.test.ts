import { afterEach, describe, expect, it, vi } from "vitest";
import { signIn } from "./auth";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

// Sign-in used to land on the home page whatever page it started from.
describe("signIn", () => {
  it("sends the current page so sign-in can return to it", () => {
    vi.stubEnv("NEXT_PUBLIC_BACKEND_URL", "https://api.test");
    const location = { pathname: "/u/octocat", search: "?x=1", href: "" };
    vi.stubGlobal("location", location);
    signIn();
    expect(location.href).toBe("https://api.test/auth/login?next=%2Fu%2Foctocat%3Fx%3D1");
  });
});
