import { Skeleton } from "@/components/ui/skeleton";

// The card page had no loading state of its own, so it showed the report's
// tall skeleton and then swapped in the much shorter card: a layout shift of
// 0.11 on phones (0.063 at 768 px), measured in production on 2026-12-01.
// This mirrors the card page's geometry instead; the paragraph is the real
// static copy, so its height matches at every width.
export default function Loading() {
  return (
    <main className="container mx-auto max-w-4xl pt-20 pb-16 px-4 sm:px-6">
      <h1 className="sr-only">Loading the Skill Issue card&hellip;</h1>
      <Skeleton className="h-4 w-24 bg-white/5" />
      <Skeleton className="mt-6 h-8 w-72 max-w-full bg-white/5 sm:h-9" />
      <p className="mt-2 text-sm text-muted-foreground max-w-prose">
        Drop this anywhere — LinkedIn, X, Discord, your portfolio. Pasting the
        link to your report shows this card inline automatically.
      </p>
      <div className="mt-8 overflow-hidden rounded-2xl border border-white/5 bg-card/30">
        <div className="aspect-[1200/630] w-full" />
      </div>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Skeleton className="h-11 w-[113px] rounded-full bg-white/5" />
        <Skeleton className="h-11 w-[140px] rounded-full bg-white/5" />
        <Skeleton className="h-11 w-[111px] rounded-full bg-white/5" />
      </div>
    </main>
  );
}
