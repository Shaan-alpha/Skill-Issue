import { cookies, headers } from "next/headers";
import { notFound } from "next/navigation";
import { ResultsView } from "@/components/results-view";
import { NotAnIndividual } from "@/components/not-an-individual";
import { RateLimited } from "@/components/rate-limited";
import { fetchOwnAnalysis } from "@/lib/own-analysis";
import { reportMetadata } from "@/lib/report-metadata";
import { Report } from "@/types";


// Backend returns 422 with { detail } when /users/{login} resolves to an
// Organization (or other non-User type). We surface the message directly
// instead of routing through error.tsx — Next.js error boundaries strip
// the actual response detail in prod and would show the generic "API may
// be down" copy, which is misleading for a deterministic input error.
type AnalysisResult =
  | { kind: "ok"; report: Report }
  | { kind: "not_individual"; detail: string }
  | { kind: "rate_limited"; retryAfterSeconds: number };

async function getAnalysis(
  username: string,
  cookieHeader: string,
): Promise<AnalysisResult> {
  const baseUrl = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

  // Forward the real client IP + a shared secret so the backend can attribute
  // proxied anonymous /analyze requests to the visitor (not this RSC's egress
  // IP). The secret is server-only — never NEXT_PUBLIC.
  const h = await headers();
  const clientIp =
    h.get("x-forwarded-for")?.split(",")[0]?.trim() || h.get("x-real-ip") || "";
  const proxySecret = process.env.INTERNAL_PROXY_SECRET || "";

  const fwd: Record<string, string> = {};
  if (cookieHeader) fwd["cookie"] = cookieHeader;
  if (proxySecret) fwd["x-internal-secret"] = proxySecret;
  if (clientIp) fwd["x-client-ip"] = clientIp;

  const res = await fetch(`${baseUrl}/analyze/${encodeURIComponent(username)}`, {
    cache: "no-store",
    headers: fwd,
  });

  if (res.status === 404 || res.status === 400) notFound();
  if (res.status === 429) {
    let retryAfterSeconds = 3600;
    try {
      const body = (await res.json()) as { retry_after_seconds?: number };
      if (typeof body.retry_after_seconds === "number") {
        retryAfterSeconds = body.retry_after_seconds;
      }
    } catch {
      // fall through with the default
    }
    return { kind: "rate_limited", retryAfterSeconds };
  }
  if (res.status === 422) {
    let detail = `'${username}' is a GitHub organization, not a user.`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // fall through with the default message
    }
    return { kind: "not_individual", detail };
  }
  if (!res.ok) throw new Error(`Backend returned ${res.status}`);

  return { kind: "ok", report: (await res.json()) as Report };
}


// The same shape as the card page's: params are request data, and this route
// already renders dynamically (cookies, the analysis), so it adds no new
// constraint under Cache Components.
export async function generateMetadata({
  params,
}: {
  params: Promise<{ username: string }>;
}) {
  const { username } = await params;
  return reportMetadata(username);
}

export default async function AnalysisPage({
  params,
}: {
  params: Promise<{ username: string }>;
}) {
  const { username } = await params;
  const cookieStore = await cookies();
  const cookieHeader = cookieStore
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");

  const result = await getAnalysis(username, cookieHeader);
  if (result.kind === "not_individual") {
    return <NotAnIndividual username={username} detail={result.detail} />;
  }
  if (result.kind === "rate_limited") {
    return <RateLimited retryAfterSeconds={result.retryAfterSeconds} />;
  }

  const { report } = result;
  // Use the canonical login from the backend response, not the URL slug —
  // GitHub logins are case-insensitive in URLs but the backend stores the
  // canonical case (e.g. URL `/u/shaan-alpha`, stored target_login
  // `Shaan-alpha`). Matching by the URL slug would miss the row and leave
  // the owner's Share-menu items.
  const own = await fetchOwnAnalysis(report.username, cookieHeader);

  return <ResultsView report={report} username={username} own={own} />;
}
