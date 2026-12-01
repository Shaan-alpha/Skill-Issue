import { describe, expect, it } from "vitest";

import { NEUTRAL_BADGE_SVG, badgeMarkdown, badgeUrl } from "./badge";

describe("the README badge", () => {
  it("lives at a permanent address", () => {
    expect(badgeUrl("Shaan-alpha")).toBe("https://skillissue.tech/badge/Shaan-alpha.svg");
  });

  // Fixed alt text: a tier or score in it would go stale.
  it("comes as a Markdown snippet linking to the report", () => {
    expect(badgeMarkdown("Shaan-alpha")).toBe(
      "[![Skill Issue score](https://skillissue.tech/badge/Shaan-alpha.svg)](https://skillissue.tech/u/Shaan-alpha)",
    );
  });

  it("falls back to the neutral image", () => {
    expect(NEUTRAL_BADGE_SVG).toContain("analyze →");
    expect(NEUTRAL_BADGE_SVG).toContain('aria-label="Skill Issue: analyze this profile"');
  });
});
