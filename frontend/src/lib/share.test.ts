import { describe, expect, it } from "vitest";

import type { Report } from "@/types";

import { linkedInShareUrl, reportUrl, shareText, snapshotUrl, xShareUrl } from "./share";

const empty = { points: 0, evidence: [] };

function report(overrides: Partial<Report> = {}): Report {
  return {
    username: "octocat",
    display_name: "The Octocat",
    tier: {
      name: "Student Builder",
      sub_rank: 0,
      band: [20, 35],
      next_tier: "Entry-Level Engineer",
      pts_to_next: 11,
      prev_tier: "Hobbyist",
      pts_above_prev: 4,
    },
    badges: [],
    breakdown: {
      repo_quality: { ...empty, max_points: 30 },
      engineering_maturity: { ...empty, max_points: 20 },
      oss_collab: { ...empty, max_points: 15 },
      consistency: { ...empty, max_points: 10 },
      recruiter_signal: { ...empty, max_points: 15 },
      learning_trajectory: { ...empty, max_points: 10 },
    },
    total: 24,
    generated_at: "2026-12-02T10:00:00Z",
    ...overrides,
  };
}

describe("share links", () => {
  it("point at the public report and at a snapshot", () => {
    expect(reportUrl("Shaan-alpha")).toBe("https://skillissue.tech/u/Shaan-alpha");
    expect(snapshotUrl("abc123def456")).toBe("https://skillissue.tech/share/abc123def456");
  });

  it("name the person, the tier and the score", () => {
    expect(shareText(report())).toBe("The Octocat on Skill Issue: Student Builder, 24/100");
  });

  it("fall back to the login for a blank name", () => {
    expect(shareText(report({ display_name: "  " }))).toBe(
      "octocat on Skill Issue: Student Builder, 24/100",
    );
  });

  it("encode X's and LinkedIn's share addresses", () => {
    const url = "https://skillissue.tech/u/octocat";

    expect(xShareUrl(url, "A & B / C")).toBe(
      "https://x.com/intent/post?text=A%20%26%20B%20%2F%20C&url=https%3A%2F%2Fskillissue.tech%2Fu%2Foctocat",
    );
    expect(linkedInShareUrl(url)).toBe(
      "https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Fskillissue.tech%2Fu%2Foctocat",
    );
  });
});
