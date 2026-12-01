"use client";

import { Suspense, useId, type ReactNode } from "react";
import { Collapsible } from "@base-ui/react/collapsible";
import { ChevronDown, LogIn } from "lucide-react";
import { signIn, useSession } from "@/lib/auth";
import { points } from "@/lib/tier";
import type { Effort, LevelUp, Opportunity, Report } from "@/types";

const EFFORT_LABEL: Record<Exclude<Effort, "time">, string> = {
  minutes: "a few minutes",
  hour: "an hour",
  project: "a project",
};
const EFFORT_ORDER: Record<Effort, number> = { minutes: 0, hour: 1, project: 2, time: 3 };

function everyMissed(report: Report): Opportunity[] {
  return Object.values(report.breakdown).flatMap((result) => result.missed ?? []);
}

// Under a "Comes with time" trigger the backend's "Comes with time: …" prefix
// would read twice.
function withoutTimePrefix(move: Opportunity): Opportunity {
  const rest = move.action.replace(/^Comes with time: /, "");
  return { ...move, action: rest.charAt(0).toUpperCase() + rest.slice(1) };
}

// When the moves fall short. Time gets the credit only for points the time
// list can bring; otherwise (data GitHub withheld, say) the line says what
// the moves add, and nothing more.
function shortfallLine(levelUp: LevelUp, gained: number, short: number, timePoints: number): string {
  if (levelUp.route.length === 0) {
    return levelUp.pts_needed <= timePoints
      ? `All ${points(levelUp.pts_needed)} come only with time`
      : `No move this report can suggest reaches ${levelUp.target_tier}`;
  }
  return short <= timePoints
    ? `The other ${points(short)} come only with time`
    : `These moves add ${gained} of the ${points(levelUp.pts_needed)} needed`;
}

function Move({ move }: { move: Opportunity }) {
  return (
    <li className="flex items-start gap-3">
      <span className="mt-0.5 min-w-9 shrink-0 rounded-full bg-accent/10 px-1.5 py-px text-center font-mono text-xs tabular-nums text-accent">
        +{move.points}
      </span>
      <div className="min-w-0 space-y-1">
        <p className="text-sm leading-snug text-foreground [overflow-wrap:anywhere]">{move.action}</p>
        {(move.now || move.effort !== "time") && (
          <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
            {move.now && <span>{move.now}</span>}
            {move.effort !== "time" && (
              <span className="rounded-full border border-white/10 px-2 py-px">
                {EFFORT_LABEL[move.effort]}
              </span>
            )}
          </p>
        )}
      </div>
    </li>
  );
}

function ComesWithTime({ moves }: { moves: Opportunity[] }) {
  if (moves.length === 0) return null;
  const total = moves.reduce((sum, move) => sum + move.points, 0);
  return (
    <Collapsible.Root className="border-t border-white/5 pt-1">
      <Collapsible.Trigger className="group -mx-1 flex min-h-11 w-[calc(100%+0.5rem)] items-center justify-between gap-2 rounded-md px-1 text-left text-xs font-medium text-muted-foreground transition-colors hover:text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent">
        <span>Comes with time · {points(total)}</span>
        <ChevronDown
          className="h-3.5 w-3.5 shrink-0 transition-transform duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] group-data-[panel-open]:rotate-180"
          aria-hidden="true"
        />
      </Collapsible.Trigger>
      <Collapsible.Panel className="h-[var(--collapsible-panel-height)] overflow-hidden transition-[height] duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] data-[ending-style]:h-0 data-[starting-style]:h-0">
        <ul className="space-y-3 pb-1 pt-2">
          {moves.map((move) => (
            <Move key={move.signal} move={withoutTimePrefix(move)} />
          ))}
        </ul>
      </Collapsible.Panel>
    </Collapsible.Root>
  );
}

function SignInLine() {
  return (
    <div className="mt-auto flex flex-wrap items-center justify-between gap-3 border-t border-white/5 pt-4 text-sm">
      <span className="text-muted-foreground">Sign in to save this report and see it change</span>
      <button
        type="button"
        onClick={signIn}
        className="relative tap-target inline-flex items-center gap-2 rounded-full border border-border bg-card/60 px-4 py-1.5 text-xs font-medium transition-colors hover:bg-card/80"
      >
        <LogIn className="size-3.5" aria-hidden="true" />
        Sign in with GitHub
      </button>
    </div>
  );
}

// The session is read here, inside its own Suspense boundary. Read at the top
// of the report, it suspended the whole report right after hydration while
// /me was in flight, so every report fell back to its skeleton.
function SignInWhenSignedOut() {
  return useSession() ? null : <SignInLine />;
}

// The plan beside the score: the cheapest moves to the next tier, what only
// time brings, and, for a signed-out visitor, a way to keep the report.
// `showSignIn` says whether this view may offer sign-in at all (a shared view
// never does); the line itself shows only while nobody is signed in.
export function LevelUpCard({ report, showSignIn }: { report: Report; showSignIn: boolean }) {
  const headingId = useId();
  const missed = everyMissed(report);
  const timeMoves = missed.filter((move) => move.effort === "time");
  const timePoints = timeMoves.reduce((sum, move) => sum + move.points, 0);
  const { tier, level_up: levelUp } = report;

  let heading: ReactNode;
  let body: ReactNode;
  if (tier.next_tier === null || tier.pts_to_next === null) {
    // The top tier has no route; what's left is every move not yet made.
    const left = missed
      .filter((move) => move.effort !== "time" && !move.unlocks_at)
      .sort((a, b) => EFFORT_ORDER[a.effort] - EFFORT_ORDER[b.effort]);
    heading = "Top tier";
    body = (
      <>
        <p className="text-sm text-muted-foreground">
          {report.total >= 100 ? "Every point earned" : `${points(100 - report.total)} left to earn`}
        </p>
        {left.length > 0 && (
          <ul className="space-y-4">
            {left.map((move) => (
              <Move key={move.signal} move={move} />
            ))}
          </ul>
        )}
      </>
    );
  } else {
    heading = (
      <>
        <span>Path to {tier.next_tier}</span>
        {/* On a phone the points wrap below the tier; a separator would dangle. */}
        <span aria-hidden="true" className="hidden text-muted-foreground sm:inline">
          ·
        </span>
        <span className="font-mono text-base text-accent sm:text-lg">{points(tier.pts_to_next)}</span>
      </>
    );
    if (!levelUp) {
      // Stored before v1.1.0: there is no route until the next analysis.
      body = <p className="text-sm text-muted-foreground">Re-analyze to see the level-up plan</p>;
    } else {
      const gained = levelUp.route.reduce((sum, step) => sum + step.opportunity.points, 0);
      const short = levelUp.pts_needed - gained;
      body = (
        <>
          {levelUp.route.length > 0 && (
            <ul className="space-y-4">
              {levelUp.route.map((step) => (
                <Move key={step.opportunity.signal} move={step.opportunity} />
              ))}
            </ul>
          )}
          <p className="text-sm font-medium text-foreground">
            {levelUp.reaches_target
              ? `= ${report.total + gained}, ${levelUp.target_tier}`
              : shortfallLine(levelUp, gained, short, timePoints)}
          </p>
        </>
      );
    }
  }

  return (
    <section
      aria-labelledby={headingId}
      className="glass flex h-full flex-col gap-5 rounded-3xl p-6 sm:p-8"
    >
      <h2
        id={headingId}
        className="flex flex-wrap items-baseline gap-x-2 text-xl font-semibold tracking-tight text-white sm:text-2xl"
      >
        {heading}
      </h2>
      {body}
      <ComesWithTime moves={timeMoves} />
      {showSignIn && (
        // Until the session answers, the line holds its place, as the server
        // rendered it (the server has no session).
        <Suspense fallback={<SignInLine />}>
          <SignInWhenSignedOut />
        </Suspense>
      )}
    </section>
  );
}
