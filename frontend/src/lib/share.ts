import { siteOrigin } from "@/lib/site";
import type { Report } from "@/types";

// The public report: the address anyone can open and pass on.
export function reportUrl(login: string): string {
  return `${siteOrigin()}/u/${encodeURIComponent(login)}`;
}

// An owner's snapshot of a saved analysis.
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
