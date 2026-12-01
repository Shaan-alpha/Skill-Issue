import type { OwnAnalysis } from "@/types";

// The signed-in viewer's saved analysis of `login`, looked up directly (v1.2.0).
// Scanning the first page of /me/analyses missed it past someone's 20 most
// recent, which hid their snapshot link and README badge on their own report.
export async function fetchOwnAnalysis(
  login: string,
  cookieHeader: string,
): Promise<OwnAnalysis | null> {
  if (!cookieHeader.includes("si_session")) return null;
  const base = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";
  try {
    const r = await fetch(`${base}/me/analyses/by-target/${encodeURIComponent(login)}`, {
      headers: { cookie: cookieHeader },
      cache: "no-store",
    });
    if (!r.ok) return null;
    const a = (await r.json()) as {
      id: number;
      is_public: boolean;
      share_slug: string | null;
      badge_enabled: boolean;
    };
    return {
      id: a.id,
      isPublic: a.is_public,
      shareSlug: a.share_slug,
      badgeEnabled: a.badge_enabled,
    };
  } catch {
    return null;
  }
}
