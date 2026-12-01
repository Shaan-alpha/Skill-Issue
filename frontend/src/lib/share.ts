import { siteOrigin } from "@/lib/site";
import type { Report, ShareResponse } from "@/types";

// The public report: the address anyone can open and pass on.
export function reportUrl(login: string): string {
  return `${siteOrigin()}/u/${encodeURIComponent(login)}`;
}

// An owner's public link to a saved analysis, /share/<slug> ("snapshot" in the
// code; the page shows the latest run, so people see "public link").
export function snapshotUrl(slug: string): string {
  return `${siteOrigin()}/share/${encodeURIComponent(slug)}`;
}

// Neutral wording that reads right whoever shares it: the person, tier, score.
export function shareText(report: Report): string {
  const name = report.display_name?.trim() || report.username;
  return `${name} on Skill Issue: ${report.tier.name}, ${report.total}/100`;
}

export function xShareUrl(url: string, text: string): string {
  return `https://x.com/intent/post?text=${encodeURIComponent(text)}&url=${encodeURIComponent(url)}`;
}

export function linkedInShareUrl(url: string): string {
  return `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`;
}

// --- The owner's actions on their saved analysis (browser only) -------------

function backendUrl(path: string): string {
  const base = process.env.NEXT_PUBLIC_BACKEND_URL?.replace(/\/$/, "") ?? "";
  return `${base}${path}`;
}

async function send(path: string, method: "POST" | "DELETE"): Promise<Response> {
  const r = await fetch(backendUrl(path), { method, credentials: "include" });
  if (!r.ok) throw new Error(`${method} ${path} answered ${r.status}`);
  return r;
}

// Makes the public link live; a link revoked earlier comes back unchanged.
export async function createSnapshot(analysisId: number): Promise<ShareResponse> {
  return (await send(`/analyses/${analysisId}/share`, "POST")).json();
}

export async function revokeSnapshot(analysisId: number): Promise<void> {
  await send(`/analyses/${analysisId}/share`, "DELETE");
}

export async function setBadge(analysisId: number, on: boolean): Promise<void> {
  await send(`/analyses/${analysisId}/badge`, on ? "POST" : "DELETE");
}
