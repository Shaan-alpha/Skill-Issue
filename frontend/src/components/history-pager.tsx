import Link from "next/link";

// Matches the backend's page size for /me/analyses (routers/me.py).
export const HISTORY_PAGE_SIZE = 20;

// A hand-edited ?page= lands on a real page: anything but a positive whole
// number reads as page 1.
export function parsePage(raw: string | undefined): number {
  if (!raw || !/^\d+$/.test(raw)) return 1;
  const page = Number(raw);
  return page >= 1 ? page : 1;
}

export function lastPage(total: number, pageSize: number): number {
  return Math.max(1, Math.ceil(total / pageSize));
}

interface HistoryPagerProps {
  page: number;
  total: number;
  pageSize: number;
  sort: string;
}

const linkClass =
  "inline-flex min-h-11 items-center rounded-full border border-border px-4 text-muted-foreground transition-colors hover:text-foreground";

export function HistoryPager({ page, total, pageSize, sort }: HistoryPagerProps) {
  if (total <= pageSize) return null;
  const last = lastPage(total, pageSize);
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);
  const href = (n: number) => `/me?sort=${encodeURIComponent(sort)}&page=${n}`;

  return (
    <nav aria-label="History pages" className="mt-8 flex items-center justify-between gap-3 text-sm">
      <span>
        {page > 1 ? (
          <Link href={href(page - 1)} className={linkClass}>
            Previous
          </Link>
        ) : null}
      </span>
      <span className="text-muted-foreground tabular-nums">{`${from}–${to} of ${total}`}</span>
      <span>
        {page < last ? (
          <Link href={href(page + 1)} className={linkClass}>
            Next
          </Link>
        ) : null}
      </span>
    </nav>
  );
}
