import { Skeleton } from "@/components/ui/skeleton";

// Skeleton structure mirrors ResultsView's render order exactly so the
// skeleton→real swap doesn't shift the layout. Sections, in order (v1.1.0):
//   1. Header (back link; avatar, name and login line; GitHub button)
//   2. PositionBar (tier + progress bar)
//   3. BadgeRow (3-5 chips)
//   4. Aggregate-score panel + level-up plan card (lg:grid-cols-3)
//   5. NarrativeCard (controls + streaming text area)
//   6. Scoring matrix (6 cards)
//   7. Analyze another profile (search)
//   8. Footer (version line)
// SaveShareControls renders nothing for a signed-out visitor, so it has no
// placeholder.
export default function Loading() {
  return (
    <div className="min-h-screen bg-background px-4 py-6 sm:px-6 sm:py-12">
      <main className="mx-auto max-w-6xl animate-in space-y-8 sm:space-y-12">
        <h1 className="sr-only">Loading engineering report&hellip;</h1>
        {/* 1. Header */}
        <header className="space-y-5">
          <Skeleton className="h-5 w-28 bg-white/5" />
          <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
            <div className="flex min-w-0 items-center gap-3 sm:gap-4">
              <Skeleton className="size-12 shrink-0 rounded-full bg-white/5 sm:size-14" />
              <div className="space-y-2">
                <Skeleton className="h-6 w-48 max-w-full bg-white/5 sm:h-7" />
                <Skeleton className="h-4 w-56 max-w-full bg-white/5" />
              </div>
            </div>
            <Skeleton className="h-8 w-8 rounded-full bg-white/5" />
          </div>
        </header>

        {/* 2. PositionBar */}
        <section className="glass space-y-3 rounded-2xl p-4 sm:p-6">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
            <Skeleton className="h-4 w-40 bg-white/5" />
            <Skeleton className="h-3 w-32 bg-white/5" />
          </div>
          <div className="grid grid-cols-7 gap-1">
            {Array.from({ length: 7 }).map((_, i) => (
              <Skeleton key={i} className="h-2 rounded-full bg-white/5" />
            ))}
          </div>
          <div className="grid grid-cols-7 gap-1">
            {Array.from({ length: 7 }).map((_, i) => (
              <Skeleton key={i} className="h-3 w-8 justify-self-center bg-white/5" />
            ))}
          </div>
        </section>

        {/* 3. BadgeRow */}
        <div className="flex flex-wrap gap-x-2 gap-y-7">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-6 w-24 rounded-full bg-white/5" />
          ))}
        </div>

        {/* 4. Aggregate-score panel + level-up plan card */}
        <section className="grid grid-cols-1 gap-6 lg:grid-cols-3 lg:gap-8">
          <div className="glass flex flex-col items-center justify-center space-y-4 rounded-3xl p-6 text-center sm:p-8 lg:col-span-1">
            <Skeleton className="h-4 w-32 bg-white/5" />
            <Skeleton className="h-36 w-36 rounded-full bg-white/5 sm:h-48 sm:w-48" />
            <Skeleton className="h-7 w-40 bg-white/5" />
            <Skeleton className="h-5 w-36 rounded-full bg-white/5" />
          </div>
          <div className="glass flex flex-col gap-5 rounded-3xl p-6 sm:p-8 lg:col-span-2">
            <Skeleton className="h-7 w-3/4 bg-white/5 sm:h-8" />
            <div className="space-y-4">
              {Array.from({ length: 2 }).map((_, i) => (
                <div key={i} className="flex items-start gap-3">
                  <Skeleton className="h-5 w-9 shrink-0 rounded-full bg-white/5" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-4 w-5/6 bg-white/5" />
                    <Skeleton className="h-4 w-24 rounded-full bg-white/5" />
                  </div>
                </div>
              ))}
            </div>
            <Skeleton className="h-5 w-48 bg-white/5" />
            <div className="border-t border-white/5 pt-1">
              <Skeleton className="h-11 w-full bg-white/5" />
            </div>
            <div className="mt-auto flex flex-wrap items-center justify-between gap-3 border-t border-white/5 pt-4">
              <Skeleton className="h-4 w-72 max-w-full bg-white/5" />
              <Skeleton className="h-8 w-40 rounded-full bg-white/5" />
            </div>
          </div>
        </section>

        {/* 5. NarrativeCard */}
        <section className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="space-y-2">
              <Skeleton className="h-5 w-44 bg-white/5" />
              <Skeleton className="h-3 w-72 max-w-full bg-white/5" />
            </div>
            <Skeleton className="h-8 w-40 rounded-full bg-white/5" />
          </div>
          <div className="glass rounded-2xl p-5 sm:p-6 space-y-3">
            <Skeleton className="h-4 w-full bg-white/5" />
            <Skeleton className="h-4 w-full bg-white/5" />
            <Skeleton className="h-4 w-5/6 bg-white/5" />
            <Skeleton className="h-4 w-3/4 bg-white/5" />
          </div>
        </section>

        {/* 6. Scoring matrix */}
        <section className="space-y-6">
          <div className="flex items-center gap-4">
            <Skeleton className="h-3 w-28 bg-white/5" />
            <div className="h-px flex-1 bg-white/5" />
          </div>
          <div className="grid grid-cols-1 gap-4 sm:gap-6 md:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="glass space-y-4 rounded-xl p-6">
                <div className="flex justify-between">
                  <Skeleton className="h-4 w-24 bg-white/5" />
                  <Skeleton className="h-4 w-4 bg-white/5" />
                </div>
                <Skeleton className="h-10 w-16 bg-white/5" />
                <Skeleton className="h-1.5 w-full bg-white/5" />
                <Skeleton className="h-4 w-full bg-white/5" />
              </div>
            ))}
          </div>
        </section>

        {/* 7. Analyze another profile */}
        <section className="space-y-6">
          <div className="flex items-center gap-4">
            <Skeleton className="h-3 w-44 bg-white/5" />
            <div className="h-px flex-1 bg-white/5" />
          </div>
          <div className="flex justify-center sm:justify-start">
            <div className="w-full max-w-md space-y-2">
              <div className="flex items-center gap-2">
                <Skeleton className="h-12 flex-1 rounded-lg bg-white/5" />
                <Skeleton className="h-12 w-12 rounded-lg bg-white/5" />
              </div>
              <Skeleton className="h-5 w-64 max-w-full bg-white/5" />
            </div>
          </div>
        </section>

        {/* 8. Footer */}
        <div className="pt-8 text-center sm:pt-12">
          <Skeleton className="mx-auto h-3 w-72 max-w-full bg-white/5" />
        </div>
      </main>
    </div>
  );
}
