import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { LevelUp, Opportunity, Report, Session, TierInfo } from "@/types";

const signIn = vi.fn();
const auth = vi.hoisted(() => ({ session: null as Session }));
vi.mock("@/lib/auth", () => ({ useSession: () => auth.session, signIn: () => signIn() }));

import { LevelUpCard } from "../level-up-card";

const review: Opportunity = {
  signal: "code_review",
  points: 3,
  action: "Review a pull request in another project",
  now: null,
  effort: "hour",
  unlocks_at: null,
};
const prs: Opportunity = {
  signal: "oss_contributions",
  points: 5,
  action: "Get 2 more pull requests merged into other people's repositories",
  now: "8 of 10",
  effort: "project",
  unlocks_at: null,
};
const gap: Opportunity = {
  signal: "low_dry_spell",
  points: 3,
  action: "Keep committing: a gap of 60+ days has to leave the one-year window",
  now: "longest gap: 75 days",
  effort: "time",
  unlocks_at: null,
};
const yoy: Opportunity = {
  signal: "yoy_activity",
  points: 4,
  action: "Comes with time: commits in two consecutive years",
  now: null,
  effort: "time",
  unlocks_at: null,
};

const staff: TierInfo = {
  name: "Staff Engineer",
  sub_rank: 20,
  band: [80, 90],
  next_tier: "Principal Engineer",
  pts_to_next: 8,
  prev_tier: "Senior Engineer",
  pts_above_prev: 2,
};
const principal: TierInfo = {
  name: "Principal Engineer",
  sub_rank: 0,
  band: [90, 100],
  next_tier: null,
  pts_to_next: null,
  prev_tier: "Staff Engineer",
  pts_above_prev: 4,
};

const shaansRoute: LevelUp = {
  target_tier: "Principal Engineer",
  pts_needed: 8,
  route: [
    { bucket: "oss_collab", opportunity: review },
    { bucket: "oss_collab", opportunity: prs },
  ],
  reaches_target: true,
};

function report(overrides: Partial<Report> = {}): Report {
  const bucket = (max_points: number, missed: Opportunity[] = []) => ({
    points: 0,
    max_points,
    evidence: [],
    missed,
  });
  return {
    username: "Shaan-alpha",
    tier: staff,
    badges: [],
    breakdown: {
      repo_quality: bucket(30),
      engineering_maturity: bucket(20),
      oss_collab: bucket(15, [review, prs]),
      consistency: bucket(10, [gap]),
      recruiter_signal: bucket(15),
      learning_trajectory: bucket(10, [yoy]),
    },
    total: 82,
    generated_at: "2026-12-01T10:00:00Z",
    level_up: shaansRoute,
    ...overrides,
  };
}

describe("LevelUpCard", () => {
  it("lays out the route to the next tier, move by move", () => {
    render(<LevelUpCard report={report()} showSignIn={false} />);

    expect(screen.getByRole("heading", { name: /Path to Principal Engineer/ })).toBeInTheDocument();
    expect(screen.getByText("8 pts")).toBeInTheDocument();
    expect(screen.getByText("+3")).toBeInTheDocument();
    expect(screen.getByText("Review a pull request in another project")).toBeInTheDocument();
    expect(screen.getByText("an hour")).toBeInTheDocument();
    expect(screen.getByText("+5")).toBeInTheDocument();
    expect(
      screen.getByText("Get 2 more pull requests merged into other people's repositories"),
    ).toBeInTheDocument();
    expect(screen.getByText("8 of 10")).toBeInTheDocument();
    expect(screen.getByText("a project")).toBeInTheDocument();
    expect(screen.getByText("= 90, Principal Engineer")).toBeInTheDocument();
  });

  it("says how many points come only with time when the moves fall short", () => {
    const short: LevelUp = {
      ...shaansRoute,
      route: [{ bucket: "oss_collab", opportunity: review }],
      reaches_target: false,
    };

    render(<LevelUpCard report={report({ level_up: short })} showSignIn={false} />);

    expect(screen.getByText("The other 5 pts come only with time")).toBeInTheDocument();
    expect(screen.queryByText(/^= /)).not.toBeInTheDocument();
  });

  it("says so when no move is left and every point needed comes with time", () => {
    const none: LevelUp = { ...shaansRoute, route: [], reaches_target: false };
    const old = report({ level_up: none });
    old.breakdown.learning_trajectory.missed = [
      yoy,
      { ...yoy, signal: "account_longevity", points: 3, action: "Comes with time: the account turns three on 2027-03-01" },
    ];

    render(<LevelUpCard report={old} showSignIn={false} />);

    expect(screen.getByText("All 8 pts come only with time")).toBeInTheDocument();
  });

  it("credits time when what it brings exactly covers the shortfall", () => {
    // 10 needed, the review adds 3: the 7 left are the gap (+3) and the
    // second year of commits (+4).
    const exact: LevelUp = {
      ...shaansRoute,
      pts_needed: 10,
      route: [{ bucket: "oss_collab", opportunity: review }],
      reaches_target: false,
    };

    render(<LevelUpCard report={report({ level_up: exact })} showSignIn={false} />);

    expect(screen.getByText("The other 7 pts come only with time")).toBeInTheDocument();
  });

  // Withheld PR data can leave a shortfall no time item covers; "only with
  // time" would then be untrue.
  it("never credits time with points the time list can't bring", () => {
    const short: LevelUp = {
      ...shaansRoute,
      route: [{ bucket: "oss_collab", opportunity: review }],
      reaches_target: false,
    };
    const timeless = report({ level_up: short });
    timeless.breakdown.consistency.missed = [];
    timeless.breakdown.learning_trajectory.missed = [];

    render(<LevelUpCard report={timeless} showSignIn={false} />);

    expect(screen.getByText("These moves add 3 of the 8 pts needed")).toBeInTheDocument();
    expect(screen.queryByText(/only with time/)).not.toBeInTheDocument();
  });

  it("says plainly when no move it can suggest reaches the next tier", () => {
    const none: LevelUp = { ...shaansRoute, route: [], reaches_target: false };
    const timeless = report({ level_up: none });
    timeless.breakdown.consistency.missed = [];
    timeless.breakdown.learning_trajectory.missed = [];

    render(<LevelUpCard report={timeless} showSignIn={false} />);

    expect(
      screen.getByText("No move this report can suggest reaches Principal Engineer"),
    ).toBeInTheDocument();
  });

  it("keeps what only time brings, from every bucket, in a collapsed list", () => {
    render(<LevelUpCard report={report()} showSignIn={false} />);

    const trigger = screen.getByRole("button", { name: /Comes with time/ });
    expect(screen.queryByText("Commits in two consecutive years")).not.toBeInTheDocument();

    fireEvent.click(trigger);

    expect(
      screen.getByText("Keep committing: a gap of 60+ days has to leave the one-year window"),
    ).toBeInTheDocument();
    expect(screen.getByText("longest gap: 75 days")).toBeInTheDocument();
    expect(screen.getByText("Commits in two consecutive years")).toBeInTheDocument();
    expect(screen.getByText("+4")).toBeInTheDocument();
  });

  it("calls the top tier the top tier, with what's left", () => {
    render(
      <LevelUpCard report={report({ tier: principal, total: 94, level_up: null })} showSignIn={false} />,
    );

    expect(screen.getByRole("heading", { name: /Top tier/ })).toBeInTheDocument();
    expect(screen.getByText("6 pts left to earn")).toBeInTheDocument();
    expect(screen.getByText("Review a pull request in another project")).toBeInTheDocument();
    // Time items stay in their own (collapsed) list.
    expect(screen.queryByText(/Keep committing/)).not.toBeInTheDocument();
  });

  it("says every point is earned at 100", () => {
    const full = report({ tier: principal, total: 100, level_up: null });
    for (const result of Object.values(full.breakdown)) result.missed = [];

    render(<LevelUpCard report={full} showSignIn={false} />);

    expect(screen.getByText("Every point earned")).toBeInTheDocument();
  });

  it("asks a report stored before the plan existed to be re-analyzed", () => {
    const old = report();
    delete old.level_up;
    for (const result of Object.values(old.breakdown)) delete result.missed;

    render(<LevelUpCard report={old} showSignIn={false} />);

    expect(screen.getByRole("heading", { name: /Path to Principal Engineer/ })).toBeInTheDocument();
    expect(screen.getByText("Re-analyze to see the level-up plan")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Comes with time/ })).not.toBeInTheDocument();
  });

  it("offers sign-in only when asked to", () => {
    const { rerender } = render(<LevelUpCard report={report()} showSignIn />);

    expect(screen.getByText("Sign in to save this report and see it change")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Sign in/ }));
    expect(signIn).toHaveBeenCalledOnce();

    rerender(<LevelUpCard report={report()} showSignIn={false} />);
    expect(
      screen.queryByText("Sign in to save this report and see it change"),
    ).not.toBeInTheDocument();
  });
});

describe("LevelUpCard for a signed-in viewer", () => {
  afterEach(() => {
    auth.session = null;
  });

  it("never asks someone already signed in to sign in", () => {
    auth.session = { user: { id: 1, login: "alice", name: "Alice", avatar_url: null } };

    render(<LevelUpCard report={report()} showSignIn />);

    expect(
      screen.queryByText("Sign in to save this report and see it change"),
    ).not.toBeInTheDocument();
  });
});
