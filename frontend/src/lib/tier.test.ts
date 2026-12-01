import { describe, expect, it } from "vitest";
import type { TierInfo } from "@/types";
import { ladderFills, pointsToNextCaption, pointsToNextChip } from "./tier";

const senior78: TierInfo = {
  name: "Senior Engineer",
  sub_rank: 87,
  band: [65, 80],
  next_tier: "Staff Engineer",
  pts_to_next: 2,
  prev_tier: "Professional Developer",
  pts_above_prev: 13,
};

const staff89: TierInfo = {
  name: "Staff Engineer",
  sub_rank: 90,
  band: [80, 90],
  next_tier: "Principal Engineer",
  pts_to_next: 1,
  prev_tier: "Senior Engineer",
  pts_above_prev: 9,
};

const entry35: TierInfo = {
  name: "Entry-Level Engineer",
  sub_rank: 0,
  band: [35, 50],
  next_tier: "Professional Developer",
  pts_to_next: 15,
  prev_tier: "Student Builder",
  pts_above_prev: 0,
};

const principal: TierInfo = {
  name: "Principal Engineer",
  sub_rank: 0,
  band: [90, 100],
  next_tier: null,
  pts_to_next: null,
  prev_tier: "Staff Engineer",
  pts_above_prev: 0,
};

describe("pointsToNextCaption", () => {
  it("names the points and the next tier", () => {
    expect(pointsToNextCaption(senior78)).toBe("2 pts to Staff Engineer");
  });
  it("says 1 pt, not 1 pts", () => {
    expect(pointsToNextCaption(staff89)).toBe("1 pt to Principal Engineer");
  });
  it("reads the whole band on a band floor", () => {
    expect(pointsToNextCaption(entry35)).toBe("15 pts to Professional Developer");
  });
  it("says Top tier at Principal", () => {
    expect(pointsToNextCaption(principal)).toBe("Top tier");
  });
});

describe("pointsToNextChip", () => {
  it("uses the next tier's short name", () => {
    expect(pointsToNextChip(senior78)).toBe("2 pts to Staff");
    expect(pointsToNextChip(entry35)).toBe("15 pts to Professional");
  });
  it("says Top tier at Principal", () => {
    expect(pointsToNextChip(principal)).toBe("Top tier");
  });
});

describe("ladderFills", () => {
  it("fills the tiers below and part of the current one", () => {
    const fills = ladderFills(78);
    expect(fills.slice(0, 4)).toEqual([1, 1, 1, 1]);
    expect(fills[4]).toBeCloseTo(13 / 15, 5);
    expect(fills.slice(5)).toEqual([0, 0]);
  });
  it("leaves the current tier empty on its floor", () => {
    expect(ladderFills(65)).toEqual([1, 1, 1, 1, 0, 0, 0]);
    expect(ladderFills(90)).toEqual([1, 1, 1, 1, 1, 1, 0]);
  });
  it("is empty at 0 and full at 100", () => {
    expect(ladderFills(0)).toEqual([0, 0, 0, 0, 0, 0, 0]);
    expect(ladderFills(100)).toEqual([1, 1, 1, 1, 1, 1, 1]);
  });
});
