import { describe, expect, it } from "vitest";
import { reportMetadata } from "./report-metadata";

const TITLE = "octocat · Skill Issue report";
const DESCRIPTION =
  "Deterministic engineering report for @octocat: six signals, one hundred points.";

// Every report page had the site's own title, so tabs, history and bookmarks
// of different people's reports were indistinguishable.
describe("reportMetadata", () => {
  it("names the person the report is about", () => {
    const meta = reportMetadata("octocat");
    expect(meta.title).toBe(TITLE);
    expect(meta.description).toBe(DESCRIPTION);
  });

  // Child metadata replaces the parent's openGraph and twitter objects
  // wholesale. Without its own, a shared report link previewed with the site's
  // tagline and an og:url of "/", which some platforms treat as the canonical
  // link, so the preview could lead to the home page.
  it("gives link previews the report's own title and address", () => {
    const meta = reportMetadata("octocat");
    expect(meta.openGraph).toEqual({
      title: TITLE,
      description: DESCRIPTION,
      url: "/u/octocat",
      siteName: "Skill Issue",
      type: "website",
    });
    expect(meta.twitter).toEqual({
      card: "summary_large_image",
      title: TITLE,
      description: DESCRIPTION,
    });
  });
});
