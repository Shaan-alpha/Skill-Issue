import { reportUrl } from "@/lib/share";
import { siteOrigin } from "@/lib/site";

// The README badge's permanent address: once pasted into a README it can't move.
export function badgeUrl(login: string): string {
  return `${siteOrigin()}/badge/${encodeURIComponent(login)}.svg`;
}

// Fixed alt text, so a tier or score in it can never go stale.
export function badgeMarkdown(login: string): string {
  return `[![Skill Issue score](${badgeUrl(login)})](${reportUrl(login)})`;
}

// The backend's neutral badge (backend/app/badge/svg.py, neutral_badge), byte for
// byte, which a backend test checks: the stand-in when the backend can't answer,
// so a README never shows a broken image.
export const NEUTRAL_BADGE_SVG = `<svg xmlns="http://www.w3.org/2000/svg" width="138" height="20" role="img" aria-label="Skill Issue: analyze this profile"><title>Skill Issue: analyze this profile</title><clipPath id="r"><rect width="138" height="20" rx="3" fill="#fff"/></clipPath><g clip-path="url(#r)"><rect data-part="label" width="69" height="20" fill="#111111"/><rect data-part="value" x="69" width="69" height="20" fill="#a3a3a3"/></g><g font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle"><text x="34.5" y="14" fill="#ffffff" textLength="56.56" lengthAdjust="spacingAndGlyphs">Skill Issue</text><text x="103.5" y="14" fill="#0a0a0a" textLength="56.91" lengthAdjust="spacingAndGlyphs">analyze →</text></g></svg>`;
