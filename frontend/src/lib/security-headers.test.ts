import { expect, it } from "vitest";

import nextConfig from "../../next.config";

// `interest-cohort` (FLoC) left Chrome long ago, which then logged
// "Unrecognized feature" for it on every page.
it("asks only for permissions browsers still recognise", async () => {
  const [{ headers }] = await nextConfig.headers!();

  expect(headers.find((h) => h.key === "Permissions-Policy")?.value).toBe(
    "camera=(), microphone=(), geolocation=()",
  );
});
