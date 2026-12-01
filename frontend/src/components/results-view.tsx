"use client";

import { Collapsible } from "@base-ui/react/collapsible";
import { m, useReducedMotionConfig } from "framer-motion";
import { Suspense, useEffect, useId, useRef } from "react";
import {
  ChevronDown,
  Award,
  Terminal,
  Zap,
  Layers,
  GitPullRequest,
  Target,
} from "lucide-react";
import dynamic from "next/dynamic";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress, ProgressLabel } from "@/components/ui/progress";
import { SearchBar } from "@/components/search-bar";
import { Opportunity, OwnAnalysis, Report, ScoreResult } from "@/types";
import { pointsToNextChip } from "@/lib/tier";
import { PositionBar } from "@/components/position-bar";
import { ReportHeader } from "@/components/report-header";
import { PopupContainerContext } from "@/components/share-menu";
import { reportUrl } from "@/lib/share";
import { LevelUpCard } from "@/components/level-up-card";
import { BadgeRow } from "@/components/badge-row";
import { SaveShareControls } from "@/components/save-share-controls";
import { isCreator } from "@/lib/creator";
import { APP_VERSION } from "@/lib/site";
import { trackAnalyzeSubmitted } from "@/observability/events";

// NarrativeCard pulls a heavy SSE-streaming client that only matters
// once the user reaches the AI section. Defer it so the initial JS
// bundle is smaller and LCP paints sooner. CLS=0 (locked by the
// loading skeleton + header fix) means the deferred mount doesn't
// shift anything — the placeholder reserves the real card's height.
const NarrativeCard = dynamic(
  () => import("@/components/narrative-card").then((m) => ({ default: m.NarrativeCard })),
  {
    ssr: false,
    loading: () => (
      <section className="space-y-4" aria-label="AI Narrative Analysis">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
              <span>Executive Overview</span>
              <span aria-hidden="true" className="text-xs px-2 py-0.5 rounded-full bg-accent/20 text-accent font-mono font-normal">
                AI
              </span>
            </h2>
            <p className="text-xs text-muted-foreground">
              Written by the AI narrator from the evidence below. It never changes the score.
            </p>
          </div>
          <div className="h-8 w-40 rounded-full bg-white/5" aria-hidden="true" />
        </div>
        <div className="glass rounded-2xl p-5 sm:p-6 space-y-3">
          <div className="h-4 w-full rounded bg-white/5" />
          <div className="h-4 w-full rounded bg-white/5" />
          <div className="h-4 w-5/6 rounded bg-white/5" />
          <div className="h-4 w-3/4 rounded bg-white/5" />
        </div>
      </section>
    ),
  },
);


interface ScoreCardProps {
  title: string;
  result: ScoreResult;
  icon: React.ReactNode;
  description: string;
  delay: number;
}

// A signal not yet earned: an outline marker and muted points, so it never
// reads as earned. A gated move says which tier unlocks it.
function NotYetRow({ move }: { move: Opportunity }) {
  return (
    <li className="flex items-start gap-2.5 text-xs leading-relaxed">
      <span className="mt-px min-w-8 shrink-0 rounded-full border border-white/15 px-1.5 py-px text-center font-mono text-[11px] tabular-nums text-muted-foreground">
        +{move.points}
      </span>
      <span className="min-w-0 break-words text-muted-foreground">
        <span>{move.action}</span>
        {move.now && (
          <>
            <span aria-hidden="true"> · </span>
            <span>{move.now}</span>
          </>
        )}
        {move.unlocks_at && (
          <>
            <span aria-hidden="true"> · </span>
            <span>unlocks at {move.unlocks_at}</span>
          </>
        )}
      </span>
    </li>
  );
}

// Every point is backed by evidence; this is where a reader sees it. Rows
// that earned points carry their weight, context rows (weight 0) carry none,
// and what the card is still missing follows them.
function EvidenceList({ title, result }: { title: string; result: ScoreResult }) {
  const { points, max_points, evidence } = result;
  // Absent on reports stored before v1.1.0, which render as they always did.
  const missed = result.missed ?? [];
  const notYetId = useId();
  return (
    <Collapsible.Root className="border-t border-white/5 pt-1">
      <Collapsible.Trigger className="group -mx-1 flex min-h-11 w-[calc(100%+0.5rem)] items-center justify-between gap-2 rounded-md px-1 text-left text-xs font-medium text-muted-foreground transition-colors hover:text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent">
        <span>
          Why {points} of {max_points}
          <span className="sr-only"> points in {title}</span>
        </span>
        <ChevronDown
          className="h-3.5 w-3.5 shrink-0 transition-transform duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] group-data-[panel-open]:rotate-180"
          aria-hidden="true"
        />
      </Collapsible.Trigger>
      <Collapsible.Panel className="h-[var(--collapsible-panel-height)] overflow-hidden transition-[height] duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] data-[ending-style]:h-0 data-[starting-style]:h-0">
        <ul className="space-y-2 pb-1 pt-1">
          {evidence.length === 0 ? (
            <li className="text-xs leading-relaxed text-muted-foreground">
              Nothing in this bucket has earned points yet.
            </li>
          ) : (
            evidence.map((row) => (
              <li key={row.signal} className="flex items-start gap-2.5 text-xs leading-relaxed">
                {row.weight > 0 ? (
                  <span className="mt-px min-w-8 shrink-0 rounded-full bg-accent/10 px-1.5 py-px text-center font-mono text-[11px] tabular-nums text-accent">
                    +{row.weight}
                  </span>
                ) : (
                  <span className="flex min-w-8 shrink-0 justify-center pt-2" aria-hidden="true">
                    <span className="h-1 w-1 rounded-full bg-white/25" />
                  </span>
                )}
                <span className="min-w-0 break-words text-muted-foreground">{row.detail}</span>
              </li>
            ))
          )}
        </ul>
        {missed.length > 0 && (
          <div className="space-y-2 pb-1 pt-2">
            <p
              id={notYetId}
              className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground"
            >
              Not yet
            </p>
            <ul aria-labelledby={notYetId} className="space-y-2">
              {missed.map((move) => (
                <NotYetRow key={move.signal} move={move} />
              ))}
            </ul>
          </div>
        )}
      </Collapsible.Panel>
    </Collapsible.Root>
  );
}

function ScoreItem({ title, result, icon, description, delay }: ScoreCardProps) {
  const { points, max_points } = result;
  return (
    <m.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
    >
      <Card className="glass glass-hover h-full border-none shadow-none">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-muted-foreground uppercase tracking-wider">
            <h3>{title}</h3>
          </CardTitle>
          <div className="h-4 w-4 text-accent" aria-hidden="true">{icon}</div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-bold">{points}</span>
            <span className="text-sm text-muted-foreground">/ {max_points}</span>
          </div>
          <Progress value={(points / max_points) * 100} className="h-1.5 bg-white/5">
            <ProgressLabel className="sr-only">
              {title}: {points} of {max_points} points
            </ProgressLabel>
          </Progress>
          {/* Two lines reserved, so every card's "Why" row lines up across a
              grid row even where a description fits on one line. */}
          <p className="min-h-[2lh] text-xs leading-relaxed text-muted-foreground">
            {description}
          </p>
          <EvidenceList title={title} result={result} />
        </CardContent>
      </Card>
    </m.div>
  );
}

interface ResultsViewProps {
  report: Report;
  username?: string;
  sharedNarrative?: boolean; // Task 25/26 — skip live SSE stream on share pages
  // What the Share menu shares: the public report unless the page says otherwise.
  shareUrl?: string;
  // The signed-in viewer's saved analysis of this profile (v1.2.0).
  own?: OwnAnalysis | null;
}

export function ResultsView({
  report,
  sharedNarrative,
  shareUrl,
  own,
}: ResultsViewProps) {
  // `cacheComponents: true` makes Next 16 hide this route behind
  // React's <Activity> rather than unmounting it, and every effect re-runs on
  // each hide→show transition. Without a guard, one browser back-then-forward
  // counted as a second analysis in PostHog. Refs survive those transitions, so
  // keying on the report identity reports once per analysis — a genuinely new
  // report (different user or a refreshed run) still fires.
  const reportedRef = useRef<string | null>(null);
  // The Share menu opens here, inside <main>, not in <body>.
  const popups = useRef<HTMLDivElement>(null);
  // Framer's reducedMotion="user" skips transforms and layout, not the
  // ring's strokeDashoffset sweep: with reduced motion the ring starts at the
  // score instead of sweeping to it.
  const reduceMotion = useReducedMotionConfig();
  useEffect(() => {
    if (!report) return;
    const reportKey = `${report.username}:${report.generated_at}`;
    if (reportedRef.current === reportKey) return;
    reportedRef.current = reportKey;
    trackAnalyzeSubmitted({
      tier: report.tier.name,
      score: report.total,
      badge_count: report.badges.length,
    });
  }, [report]);

  const creator = isCreator(report.username);
  const searchHeadingId = useId();
  const { breakdown } = report;
  const items = [
    {
      name: "Repo Quality",
      result: breakdown.repo_quality,
      icon: <Terminal />,
      desc: "Do your repos look maintained — READMEs, tests, deploys, licenses?",
    },
    {
      name: "Engineering Maturity",
      result: breakdown.engineering_maturity,
      icon: <Layers />,
      desc: "Typed languages, CI pipelines, real architecture — not just scripts.",
    },
    {
      name: "OSS & Collaboration",
      result: breakdown.oss_collab,
      icon: <GitPullRequest />,
      desc: "Do you ship into other people's codebases, or only your own?",
    },
    {
      name: "Consistency",
      result: breakdown.consistency,
      icon: <Zap />,
      desc: "Commit rhythm over months — momentum, not a single sprint.",
    },
    {
      name: "Recruiter Signal",
      result: breakdown.recruiter_signal,
      icon: <Target />,
      desc: "What a hiring manager sees first: profile README, pins, bio, links, stars.",
    },
    {
      name: "Learning Trajectory",
      result: breakdown.learning_trajectory,
      icon: <Award />,
      desc: "Staying power: account age, new projects this year, activity year over year.",
    },
  ];

  return (
    <div className={`min-h-screen bg-background px-4 py-6 sm:px-6 sm:py-12${creator ? " creator-theme" : ""}`}>
      <main className="mx-auto max-w-6xl space-y-8 sm:space-y-12">
        {/* First and `contents`: the slot draws no box and is never the last
            child, so space-y's gaps don't move when the menu opens. */}
        <div ref={popups} className="contents" />
        <PopupContainerContext value={popups}>
          <ReportHeader
            report={report}
            creator={creator}
            shareUrl={shareUrl ?? reportUrl(report.username)}
            own={sharedNarrative ? null : own}
          />
        </PopupContainerContext>

        {/* Saving and sharing are for a signed-in viewer; a shared view has
            neither. Its own boundary: it reads the session, which suspends
            right after hydration while /me is in flight, and the report must
            not go with it. */}
        {!sharedNarrative && (
          <Suspense fallback={null}>
            <SaveShareControls />
          </Suspense>
        )}

        <PositionBar tier={report.tier} total={report.total} />
        <BadgeRow badges={report.badges} />

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-3 lg:gap-8">
          <m.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4 }}
            className="glass flex flex-col items-center justify-center space-y-4 rounded-3xl p-6 text-center sm:p-8 lg:col-span-1"
          >
            <span className="text-sm font-medium uppercase tracking-widest text-muted-foreground">
              Aggregate Score
            </span>
            <div className="relative flex items-center justify-center">
              <svg
                viewBox="0 0 192 192"
                className="h-36 w-36 -rotate-90 sm:h-48 sm:w-48"
                aria-hidden="true"
              >
                <circle
                  cx="96"
                  cy="96"
                  r="88"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="4"
                  className="text-white/5"
                />
                <m.circle
                  cx="96"
                  cy="96"
                  r="88"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="4"
                  strokeDasharray={552.92}
                  initial={reduceMotion ? false : { strokeDashoffset: 552.92 }}
                  animate={{ strokeDashoffset: 552.92 * (1 - report.total / 100) }}
                  transition={{ duration: 1.2, ease: "easeOut", delay: 0.1 }}
                  className="text-accent"
                  strokeLinecap="round"
                />
              </svg>
              <span className="absolute text-5xl font-bold sm:text-6xl">{report.total}</span>
            </div>
            <div className="space-y-2 text-center">
              <h2 className="text-2xl font-semibold tracking-tight text-gradient sm:text-3xl">
                {report.tier.name}
              </h2>
              <div className="inline-flex items-center gap-2 rounded-full border border-accent/30 bg-accent/10 px-3 py-1 font-mono text-xs uppercase tracking-widest text-accent">
                <span className="h-1.5 w-1.5 rounded-full bg-accent" aria-hidden="true" />
                {pointsToNextChip(report.tier)}
              </div>
            </div>
          </m.div>

          <m.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4, delay: 0.1 }}
            className="lg:col-span-2"
          >
            <LevelUpCard report={report} showSignIn={!sharedNarrative} />
          </m.div>
        </section>

        <NarrativeCard username={report.username} />

        <section className="space-y-6">
          <div className="flex items-center gap-4">
            <h2 className="text-xs font-bold uppercase tracking-[0.2em] text-muted-foreground sm:text-sm">
              Scoring Matrix
            </h2>
            <div className="h-px flex-1 bg-white/5" />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:gap-6 md:grid-cols-2 lg:grid-cols-3">
            {items.map((item, i) => (
              <ScoreItem
                key={item.name}
                title={item.name}
                result={item.result}
                icon={item.icon}
                description={item.desc}
                delay={0.05 * i + 0.3}
              />
            ))}
          </div>
        </section>

        {/* The report opens on the person and the plan; the next search waits here. */}
        <section aria-labelledby={searchHeadingId} className="space-y-6">
          <div className="flex items-center gap-4">
            <h2
              id={searchHeadingId}
              className="text-xs font-bold uppercase tracking-[0.2em] text-muted-foreground sm:text-sm"
            >
              Analyze another profile
            </h2>
            <div className="h-px flex-1 bg-white/5" />
          </div>
          <div className="flex justify-center sm:justify-start">
            <SearchBar />
          </div>
        </section>

        <footer className="space-y-2 pt-8 text-center text-xs uppercase tracking-widest text-muted-foreground sm:pt-12">
          <p>Skill Issue v{APP_VERSION}</p>
        </footer>
      </main>

      <div className="fixed inset-0 -z-10 bg-[linear-gradient(to_right,#80808005_1px,transparent_1px),linear-gradient(to_bottom,#80808005_1px,transparent_1px)] bg-[size:2rem_2rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)]" />
    </div>
  );
}
