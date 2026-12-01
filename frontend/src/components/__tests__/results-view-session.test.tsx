import { render, screen } from "@testing-library/react";
import { LazyMotion, domAnimation } from "framer-motion";
import { Suspense } from "react";
import { describe, expect, it, vi } from "vitest";

import type { Report } from "@/types";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/components/narrative-card", () => ({ NarrativeCard: () => null }));
vi.mock("@/observability/events", () => ({
  trackReportShared: vi.fn(),
  trackAnalyzeSubmitted: vi.fn(),
  trackShareToggled: vi.fn(),
  trackSignInClicked: vi.fn(),
}));
// The session still loading, as it is right after hydration while /me is in
// flight: reading it suspends until the request answers.
vi.mock("@/lib/auth", async () => {
  const { use } = await vi.importActual<typeof import("react")>("react");
  const pending = new Promise<never>(() => {});
  return { useSession: () => use(pending), signIn: vi.fn() };
});

import { ResultsView } from "../results-view";

const empty = { points: 0, evidence: [] };

const report: Report = {
  username: "octocat",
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
};

// The page's own boundary: what a reader would see instead of the report.
function renderWhileTheSessionLoads(view: React.ReactNode) {
  render(
    <LazyMotion features={domAnimation}>
      <Suspense fallback={<p>page skeleton</p>}>{view}</Suspense>
    </LazyMotion>,
  );
}

describe("a report while the session is still loading", () => {
  // Reading the session at the top of the report suspended all of it: right
  // after hydration every report, shared ones included, went back to its
  // skeleton until /me answered.
  it("keeps a shared report on screen", () => {
    renderWhileTheSessionLoads(<ResultsView report={report} username="octocat" sharedNarrative />);

    expect(screen.queryByText("page skeleton")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Scoring Matrix" })).toBeInTheDocument();
  });

  it("keeps the report on screen and holds the sign-in line in place", () => {
    renderWhileTheSessionLoads(
      <ResultsView report={report} username="octocat" own={null} />,
    );

    expect(screen.queryByText("page skeleton")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Scoring Matrix" })).toBeInTheDocument();
    expect(screen.getByText("Sign in to save this report and see it change")).toBeInTheDocument();
  });

  // The owner's Share menu reads the session too (v1.2.0): only its own
  // boundary keeps that read from taking the report with it.
  it("keeps the owner's report and its Share button on screen", () => {
    renderWhileTheSessionLoads(
      <ResultsView
        report={report}
        username="octocat"
        own={{ id: 7, isPublic: true, shareSlug: "abc123def456", badgeEnabled: false }}
      />,
    );

    expect(screen.queryByText("page skeleton")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Scoring Matrix" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Share" })).toBeInTheDocument();
  });
});
