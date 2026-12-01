import type { TierInfo, TierName } from "@/types";

// The seven bands, kept in sync with backend/app/scoring/tiers.py: lower bound
// inclusive, upper exclusive, except Principal's, which includes 100.
export const TIERS: readonly { name: TierName; short: string; lower: number; upper: number }[] = [
  { name: "Hobbyist", short: "Hob", lower: 0, upper: 20 },
  { name: "Student Builder", short: "Stu", lower: 20, upper: 35 },
  { name: "Entry-Level Engineer", short: "Entry", lower: 35, upper: 50 },
  { name: "Professional Developer", short: "Pro", lower: 50, upper: 65 },
  { name: "Senior Engineer", short: "Senior", lower: 65, upper: 80 },
  { name: "Staff Engineer", short: "Staff", lower: 80, upper: 90 },
  { name: "Principal Engineer", short: "Principal", lower: 90, upper: 100 },
];

// Where a report sits on the ladder, said in points, the same unit as the
// score. The within-tier sub-rank ("87/100") read as a second score.
export function points(n: number): string {
  return `${n} ${n === 1 ? "pt" : "pts"}`;
}

export function pointsToNextCaption(tier: TierInfo): string {
  if (tier.next_tier === null || tier.pts_to_next === null) return "Top tier";
  return `${points(tier.pts_to_next)} to ${tier.next_tier}`;
}

// The score-ring chip has less room: the next tier without its role word.
export function pointsToNextChip(tier: TierInfo): string {
  if (tier.next_tier === null || tier.pts_to_next === null) return "Top tier";
  const short = tier.next_tier.replace(/ (Engineer|Developer|Builder)$/, "");
  return `${points(tier.pts_to_next)} to ${short}`;
}

// One fraction per tier: 1 for tiers already passed, the progress through the
// current one, 0 above it.
export function ladderFills(total: number): number[] {
  return TIERS.map(({ lower, upper }) => {
    if (total < lower) return 0;
    if (total >= upper) return 1;
    return (total - lower) / (upper - lower);
  });
}
