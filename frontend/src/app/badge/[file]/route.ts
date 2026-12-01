import { NEUTRAL_BADGE_SVG } from "@/lib/badge";

// GET /badge/<login>.svg — the README badge's permanent address.
//
// The backend draws the badge; this passes the image and its Cache-Control
// through, and sets its own Vercel-CDN-Cache-Control from the lifetime the
// backend names in X-Badge-CDN-Max-Age (Vercel's edge keeps a CDN header for
// itself on the backend's way back here). When the backend can't answer, the
// neutral badge stands in, never cached, so a README never shows a broken image.
const PASSED_HEADERS = ["content-type", "cache-control"];

function backendBase(): string {
  return process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";
}

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ file: string }> },
): Promise<Response> {
  const { file } = await params;
  if (!file.endsWith(".svg")) return new Response("Not found", { status: 404 });
  const login = file.slice(0, -".svg".length);
  try {
    // A fresh address each time, so nothing between here and the backend
    // answers from a cache: this route's answer is the one the CDN keeps.
    const r = await fetch(`${backendBase()}/badge/${encodeURIComponent(login)}.svg?fresh=${Date.now()}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    if (r.ok) {
      const headers = new Headers();
      for (const name of PASSED_HEADERS) {
        const value = r.headers.get(name);
        if (value) headers.set(name, value);
      }
      const cdnSeconds = r.headers.get("x-badge-cdn-max-age");
      if (cdnSeconds && /^\d+$/.test(cdnSeconds)) {
        headers.set("vercel-cdn-cache-control", `max-age=${cdnSeconds}`);
      }
      return new Response(await r.text(), { status: 200, headers });
    }
  } catch {
    // The backend is down or slow: the neutral badge below stands in.
  }
  return new Response(NEUTRAL_BADGE_SVG, {
    status: 200,
    headers: { "Content-Type": "image/svg+xml", "Cache-Control": "no-store" },
  });
}
