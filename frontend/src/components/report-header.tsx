"use client";

import { Suspense, lazy, use } from "react";
import { io } from "next/cache";
import Link from "next/link";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { ShareMenu } from "@/components/share-menu";
import { analyzedAgo } from "@/lib/time";
import type { OwnAnalysis, Report } from "@/types";

// Only a signed-in viewer with a saved analysis of this profile gets the
// owner's part and its dialogs; nobody else downloads them.
const OwnerShare = lazy(() =>
  import("@/components/owner-share").then((m) => ({ default: m.OwnerShare })),
);

// Whose report this is: their avatar, name and login, and how fresh it is.
// Reports stored before v1.1.0 carry no name or avatar, so the login stands
// in for the name and GitHub serves the avatar by login.
export function ReportHeader({
  report,
  creator,
  shareUrl,
  own,
}: {
  report: Report;
  creator: boolean;
  // The page's own address: the report, or a public link's /share/ page.
  shareUrl: string;
  own?: OwnAnalysis | null;
}) {
  // The relative time is read at request time, never captured in a static
  // shell; it may still tick over between server render and hydration.
  use(io());
  const login = report.username;
  const name = report.display_name?.trim() || login;
  const avatar = report.avatar_url || `https://github.com/${login}.png?size=96`;

  return (
    <header className="space-y-5">
      <Link
        href="/"
        className="group relative tap-target inline-flex items-center gap-2 text-sm text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4 transition-transform group-hover:-translate-x-1" aria-hidden="true" />
        Back to search
      </Link>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
        <div className="flex min-w-0 items-center gap-3 sm:gap-4">
          {/* eslint-disable-next-line @next/next/no-img-element -- the github.com fallback isn't an optimised remote host */}
          <img
            src={avatar}
            alt={`${name}'s GitHub avatar`}
            width={56}
            height={56}
            className="size-12 shrink-0 rounded-full border border-white/10 bg-white/5 sm:size-14"
          />
          <div className="min-w-0">
            <h1 className="text-xl font-semibold tracking-tight text-white [overflow-wrap:anywhere] sm:text-2xl">
              <span className="sr-only">Engineering report for </span>
              {name}
            </h1>
            <p className="flex flex-wrap items-center gap-x-2 text-sm text-muted-foreground">
              <span className="[overflow-wrap:anywhere]">@{login}</span>
              <span aria-hidden="true">·</span>
              <time dateTime={report.generated_at} suppressHydrationWarning>
                analyzed {analyzedAgo(report.generated_at, new Date())}
              </time>
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:gap-3">
          {creator && (
            <Badge className="max-w-full shrink truncate border-accent/40 bg-accent/10 font-mono text-xs text-accent">
              CREATOR · SKILL ISSUE
            </Badge>
          )}
          {own ? (
            // The owner's part reads the session; until it answers the plain
            // menu stands in, so the report never waits on it.
            <Suspense fallback={<ShareMenu report={report} url={shareUrl} />}>
              <OwnerShare report={report} url={shareUrl} own={own} />
            </Suspense>
          ) : (
            <ShareMenu report={report} url={shareUrl} />
          )}
          <Link
            href={`https://github.com/${login}`}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`Open ${login}'s GitHub profile`}
            className="glass glass-hover relative tap-target rounded-full p-2"
          >
            <ExternalLink className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </header>
  );
}
