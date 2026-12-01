import { describe, expect, it } from "vitest";
import { reportMetadata } from "./report-metadata";

// Every report page had the site's own title, so tabs, history and bookmarks
// of different people's reports were indistinguishable.
describe("reportMetadata", () => {
  it("names the person the report is about", () => {
    expect(reportMetadata("octocat")).toEqual({
      title: "octocat · Skill Issue report",
      description:
        "Deterministic engineering report for @octocat: six signals, one hundred points.",
    });
  });
});
