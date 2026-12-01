"use client";

import { m } from "framer-motion";
import type { TierInfo } from "@/types";
import { TIERS, ladderFills, pointsToNextCaption } from "@/lib/tier";

interface PositionBarProps {
  tier: TierInfo;
  total: number;
}

function valueText(tier: TierInfo, total: number): string {
  const head = `${total} points, ${tier.name}`;
  if (tier.next_tier === null || tier.pts_to_next === null) return `${head}, top tier`;
  const unit = tier.pts_to_next === 1 ? "point" : "points";
  return `${head}, ${tier.pts_to_next} ${unit} to ${tier.next_tier}`;
}

// The seven-rung ladder: one equal segment per tier, filled for tiers already
// passed and by progress through the current one. Equal segments keep every
// label under its own rung at any width (the top two bands are only 10 points
// wide, so a bar proportional to the score crowded "Staff" into "Principal").
// The score itself is on the ring beside this; here every number is points.
export function PositionBar({ tier, total }: PositionBarProps) {
  const fills = ladderFills(Math.max(0, Math.min(100, total)));

  return (
    <section className="glass space-y-3 rounded-2xl p-4 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 text-sm">
        <span className="font-semibold">{tier.name}</span>
        <span className="text-xs text-muted-foreground">{pointsToNextCaption(tier)}</span>
      </div>
      <div
        role="progressbar"
        aria-label="Position on the tier ladder"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={total}
        aria-valuetext={valueText(tier, total)}
        className="grid grid-cols-7 gap-1"
      >
        {fills.map((fill, i) => (
          <span
            key={TIERS[i].name}
            aria-hidden="true"
            className="relative h-2 overflow-hidden rounded-full bg-white/5"
          >
            <m.span
              initial={{ width: 0 }}
              animate={{ width: `${fill * 100}%` }}
              transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1], delay: 0.1 + i * 0.06 }}
              className="absolute inset-y-0 left-0 rounded-full bg-accent"
            />
          </span>
        ))}
      </div>
      {/* Below sm the columns are ~39 px, too narrow for most names: only the
          current tier is labelled there, and the edge columns align to the
          card's edges so a long name never spills past it. */}
      <div aria-hidden="true" className="grid grid-cols-7 gap-1">
        {TIERS.map((t, i) => {
          const current = t.name === tier.name;
          const align = i === 0 ? "justify-self-start" : i === TIERS.length - 1 ? "justify-self-end" : "justify-self-center";
          return (
            <span
              key={t.name}
              data-testid="ladder-label"
              // Pinned to its rung's column: a hidden label gives up its cell,
              // and auto-placement would slide the visible one under rung 1.
              style={{ gridColumnStart: i + 1 }}
              className={`${align} whitespace-nowrap text-[11px] uppercase tracking-widest ${
                current ? "text-foreground" : "hidden text-muted-foreground sm:block"
              }`}
            >
              {t.short}
            </span>
          );
        })}
      </div>
    </section>
  );
}
