import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Report } from "@/types";

import { ReportHeader } from "../report-header";

const NOW = new Date("2026-12-01T12:00:00Z");
const empty = { points: 0, evidence: [] };

function report(overrides: Partial<Report> = {}): Report {
  return {
    username: "octocat",
    display_name: "The Octocat",
    avatar_url: "https://avatars.githubusercontent.com/u/583231?v=4",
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
    generated_at: "2026-12-01T10:00:00Z",
    ...overrides,
  };
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(NOW);
});
afterEach(() => vi.useRealTimers());

describe("ReportHeader", () => {
  it("says whose report it is, under which login, and when it was made", () => {
    render(<ReportHeader shareUrl="https://skillissue.tech/u/octocat" report={report()} creator={false} />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Engineering report for The Octocat" }),
    ).toBeInTheDocument();
    expect(screen.getByText("@octocat")).toBeInTheDocument();
    expect(screen.getByText("analyzed 2 hours ago")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /The Octocat/ })).toHaveAttribute(
      "src",
      "https://avatars.githubusercontent.com/u/583231?v=4",
    );
    expect(screen.getByRole("link", { name: "Open octocat's GitHub profile" })).toHaveAttribute(
      "href",
      "https://github.com/octocat",
    );
  });

  it("falls back to the login and GitHub's avatar for a report from before v1.1.0", () => {
    render(
      <ReportHeader shareUrl="https://skillissue.tech/u/octocat" report={report({ display_name: undefined, avatar_url: undefined })} creator={false} />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Engineering report for octocat" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /octocat/ })).toHaveAttribute(
      "src",
      "https://github.com/octocat.png?size=96",
    );
  });

  it("treats a blank display name as no name", () => {
    render(<ReportHeader shareUrl="https://skillissue.tech/u/octocat" report={report({ display_name: "  " })} creator={false} />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Engineering report for octocat" }),
    ).toBeInTheDocument();
  });

  it("keeps the creator badge for the creator's own report", () => {
    const { rerender } = render(<ReportHeader shareUrl="https://skillissue.tech/u/octocat" report={report()} creator />);
    expect(screen.getByText("CREATOR · SKILL ISSUE")).toBeInTheDocument();

    rerender(<ReportHeader shareUrl="https://skillissue.tech/u/octocat" report={report()} creator={false} />);
    expect(screen.queryByText("CREATOR · SKILL ISSUE")).not.toBeInTheDocument();
  });
});
