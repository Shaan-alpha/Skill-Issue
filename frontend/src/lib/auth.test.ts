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

  // Retrying from the failure notice (/?auth=failed) brought a successful
  // sign-in back to the notice: "Sign-in didn't complete" beside the avatar.
  it("leaves the sign-in notice out of the return path", () => {
    vi.stubEnv("NEXT_PUBLIC_BACKEND_URL", "https://api.test");
    const location = { pathname: "/", search: "?auth=failed", href: "" };
    vi.stubGlobal("location", location);
    signIn();
    expect(location.href).toBe("https://api.test/auth/login?next=%2F");
  });

  it("keeps the page's other query parameters", () => {
    vi.stubEnv("NEXT_PUBLIC_BACKEND_URL", "https://api.test");
    const location = { pathname: "/me", search: "?sort=score_desc&auth=cancelled&page=2", href: "" };
    vi.stubGlobal("location", location);
    signIn();
    expect(location.href).toBe(
      "https://api.test/auth/login?next=%2Fme%3Fsort%3Dscore_desc%26page%3D2",
    );
  });
});
