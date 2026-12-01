import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { LazyMotion, domAnimation } from "framer-motion";
import { describe, expect, it, vi } from "vitest";

import type { Report } from "@/types";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/lib/auth", () => ({ useSession: () => null, signIn: vi.fn() }));
vi.mock("@/components/narrative-card", () => ({ NarrativeCard: () => null }));
vi.mock("@/observability/events", () => ({
  trackReportShared: vi.fn(),
  trackAnalyzeSubmitted: vi.fn(),
  trackShareToggled: vi.fn(),
  trackSignInClicked: vi.fn(),
}));

import { ResultsView } from "../results-view";

const empty = { points: 0, evidence: [] };

const report: Report = {
  username: "octocat",
  tier: {
    name: "Student Builder",
    sub_rank: 0,
    band: [20, 35],
    next_tier: "Entry-Level Engineer",
    pts_to_next: 15,
    prev_tier: "Hobbyist",
    pts_above_prev: 0,
  },
  badges: [],
  breakdown: {
    repo_quality: {
      points: 14,
      max_points: 30,
      evidence: [
        { signal: "readme_majority", detail: "80% of non-fork repos have READMEs", weight: 6 },
        { signal: "testing_or_ci", detail: "At least one non-fork repo has tests or CI", weight: 8 },
        { signal: "readme_depth", detail: "READMEs average 3.0 KB across 2 repos", weight: 0 },
      ],
    },
    engineering_maturity: { ...empty, max_points: 20 },
    oss_collab: { ...empty, max_points: 15 },
    consistency: { ...empty, max_points: 10 },
    recruiter_signal: { ...empty, max_points: 15 },
    learning_trajectory: { ...empty, max_points: 10 },
  },
  total: 14,
  generated_at: "2026-10-13T00:00:00Z",
};

function renderReport() {
  render(
    <LazyMotion features={domAnimation}>
      <ResultsView report={report} username="octocat" own={null} />
    </LazyMotion>,
  );
}

describe("score card headings", () => {
  // The six bucket titles were plain text, so heading navigation in a screen
  // reader skipped from "Scoring Matrix" past every card.
  it("titles each bucket card with a level-3 heading", () => {
    renderReport();
    const names = screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
    expect(names).toEqual([
      "Repo Quality",
      "Engineering Maturity",
      "OSS & Collaboration",
      "Consistency",
      "Recruiter Signal",
      "Learning Trajectory",
    ]);
  });
});

describe("score card evidence", () => {
  it("offers the evidence behind each card's points", () => {
    renderReport();
    expect(
      screen.getByRole("button", { name: "Why 14 of 30 points in Repo Quality" }),
    ).toBeInTheDocument();
    expect(screen.queryByText("80% of non-fork repos have READMEs")).not.toBeInTheDocument();
  });

  it("lists each signal with the points it earned", () => {
    renderReport();
    fireEvent.click(screen.getByRole("button", { name: /points in Repo Quality/ }));

    expect(screen.getByText("80% of non-fork repos have READMEs")).toBeInTheDocument();
    expect(screen.getByText("+6")).toBeInTheDocument();
    expect(screen.getByText("+8")).toBeInTheDocument();
    // A context row earns nothing and says nothing about points.
    expect(screen.getByText("READMEs average 3.0 KB across 2 repos")).toBeInTheDocument();
    expect(screen.queryByText("+0")).not.toBeInTheDocument();
  });

  it("says plainly when a bucket earned nothing", () => {
    renderReport();
    fireEvent.click(screen.getByRole("button", { name: /points in Engineering Maturity/ }));

    expect(screen.getByText(/nothing in this bucket has earned points yet/i)).toBeInTheDocument();
  });
});

describe("report header", () => {
  // v1.1.0: the header names the person; the mono login chip and the made-up
  // report ID said nothing the header doesn't.
  it("drops the ANALYSIS chip and the report ID line", () => {
    renderReport();
    expect(screen.queryByText(/ANALYSIS:/)).not.toBeInTheDocument();
    expect(screen.queryByText(/ID · SKILL-ISSUE/)).not.toBeInTheDocument();
  });
});

describe("level-up card", () => {
  it("offers a signed-out visitor sign-in, but never on a shared view", () => {
    const { unmount } = render(
      <LazyMotion features={domAnimation}>
        <ResultsView report={report} username="octocat" own={null} />
      </LazyMotion>,
    );
    expect(screen.getByText("Sign in to save this report and see it change")).toBeInTheDocument();
    unmount();

    render(
      <LazyMotion features={domAnimation}>
        <ResultsView report={report} username="octocat" sharedNarrative />
      </LazyMotion>,
    );
    expect(
      screen.queryByText("Sign in to save this report and see it change"),
    ).not.toBeInTheDocument();
  });
});

describe("not yet rows", () => {
  const withMissed: Report = structuredClone(report);
  withMissed.breakdown.repo_quality.missed = [
    {
      signal: "recent_activity",
      points: 6,
      action: "Push a commit to one of your own repositories",
      now: "last commit 120 days ago",
      effort: "hour",
      unlocks_at: null,
    },
    {
      signal: "license_majority",
      points: 4,
      action: "Add a licence to 1 more repository",
      now: "1 of 4 licensed",
      effort: "hour",
      unlocks_at: "Professional Developer",
    },
  ];

  function renderWithMissed() {
    render(
      <LazyMotion features={domAnimation}>
        <ResultsView report={withMissed} username="octocat" own={null} />
      </LazyMotion>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Why 14 of 30 points in Repo Quality" }));
  }

  it("lists what a card is missing after what it earned", () => {
    renderWithMissed();

    const notYet = screen.getByRole("list", { name: "Not yet" });
    const earned = screen.getByText("80% of non-fork repos have READMEs");
    expect(earned.compareDocumentPosition(notYet) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(within(notYet).getByText("Push a commit to one of your own repositories")).toBeInTheDocument();
    expect(within(notYet).getByText("last commit 120 days ago")).toBeInTheDocument();
    expect(within(notYet).getByText("+6")).toBeInTheDocument();
    expect(within(notYet).getByText("Add a licence to 1 more repository")).toBeInTheDocument();
    expect(within(notYet).getByText("1 of 4 licensed")).toBeInTheDocument();
    expect(within(notYet).getByText("+4")).toBeInTheDocument();
  });

  it("says which tier unlocks a gated move", () => {
    renderWithMissed();

    const notYet = screen.getByRole("list", { name: "Not yet" });
    expect(within(notYet).getByText("unlocks at Professional Developer")).toBeInTheDocument();
    expect(within(notYet).getAllByText(/unlocks at/)).toHaveLength(1);
  });

  it("renders a report stored before v1.1.0 as it always did", () => {
    renderReport();
    fireEvent.click(screen.getByRole("button", { name: /points in Repo Quality/ }));

    expect(screen.getByText("80% of non-fork repos have READMEs")).toBeInTheDocument();
    expect(screen.queryByText("Not yet")).not.toBeInTheDocument();
  });
});

describe("report order", () => {
  it("ends on a search for another profile, after the scoring matrix", () => {
    renderReport();

    const search = screen.getByRole("region", { name: "Analyze another profile" });
    const matrix = screen.getByRole("heading", { name: "Scoring Matrix" });
    expect(within(search).getByRole("textbox", { name: "GitHub username" })).toBeInTheDocument();
    expect(matrix.compareDocumentPosition(search) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    // The top of the report no longer holds a second search box.
    expect(screen.getAllByRole("textbox", { name: "GitHub username" })).toHaveLength(1);
  });
});

describe("share menu", () => {
  it("offers a signed-out visitor a Share button in the header", () => {
    renderReport();

    expect(screen.getByRole("button", { name: "Share" })).toBeInTheDocument();
  });

  // axe's "region": a menu portaled to <body> is content outside every landmark.
  it("opens the menu inside the report's main landmark", () => {
    renderReport();

    fireEvent.click(screen.getByRole("button", { name: "Share" }));

    expect(screen.getByRole("main")).toContainElement(screen.getByRole("menu"));
  });

  it("copies the snapshot's own address on a shared view", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    render(
      <LazyMotion features={domAnimation}>
        <ResultsView
          report={report}
          username="octocat"
          sharedNarrative
          shareUrl="https://skillissue.tech/share/abc123def456"
        />
      </LazyMotion>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Share" }));
    await act(async () => fireEvent.click(screen.getByRole("menuitem", { name: "Copy link" })));

    expect(writeText).toHaveBeenCalledWith("https://skillissue.tech/share/abc123def456");
  });
});
