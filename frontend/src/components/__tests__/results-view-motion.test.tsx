import { render } from "@testing-library/react";
import { LazyMotion, MotionConfig, domAnimation } from "framer-motion";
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

const bucket = (points: number, max_points: number) => ({ points, max_points, evidence: [] });

const report: Report = {
  username: "octocat",
  tier: {
    name: "Entry-Level Engineer",
    sub_rank: 33,
    band: [35, 50],
    next_tier: "Professional Developer",
    pts_to_next: 10,
    prev_tier: "Student Builder",
    pts_above_prev: 5,
  },
  badges: [],
  breakdown: {
    repo_quality: bucket(14, 30),
    engineering_maturity: bucket(8, 20),
    oss_collab: bucket(5, 15),
    consistency: bucket(6, 10),
    recruiter_signal: bucket(5, 15),
    learning_trajectory: bucket(2, 10),
  },
  total: 40,
  generated_at: "2026-12-01T00:00:00Z",
};

// The ring's sweep animates strokeDashoffset, which Framer's
// reducedMotion="user" doesn't cover (only transforms and layout), so the
// ring kept its 1.2 s sweep for visitors who asked for reduced motion.
const CIRCUMFERENCE = 552.92;

function ringOffset(reduce: "always" | "never"): number {
  const { container } = render(
    <LazyMotion features={domAnimation}>
      <MotionConfig reducedMotion={reduce}>
        <ResultsView report={report} />
      </MotionConfig>
    </LazyMotion>,
  );
  const ring = container.querySelector("circle[stroke-dasharray]") as SVGCircleElement;
  return Number(ring.getAttribute("stroke-dashoffset") ?? ring.style.strokeDashoffset);
}

describe("aggregate score ring", () => {
  it("sweeps in from empty for everyone else", () => {
    expect(ringOffset("never")).toBeCloseTo(CIRCUMFERENCE, 2);
  });

  it("starts at the score with reduced motion on", () => {
    expect(ringOffset("always")).toBeCloseTo(CIRCUMFERENCE * (1 - 40 / 100), 2);
  });
});
