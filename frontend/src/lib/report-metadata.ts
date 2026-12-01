import type { Metadata } from "next";

// Titles come from the URL's username alone: fetching the report for its score
// would cost a second analysis call per page view.
//
// openGraph and twitter are restated in full because a child segment's objects
// replace the root layout's wholesale (Next merges metadata shallowly). The
// preview image still comes from this route's opengraph-image file, which
// takes priority over config.
export function reportMetadata(username: string): Metadata {
  const title = `${username} · Skill Issue report`;
  const description = `Deterministic engineering report for @${username}: six signals, one hundred points.`;
  return {
    title,
    description,
    openGraph: {
      title,
      description,
      url: `/u/${encodeURIComponent(username)}`,
      siteName: "Skill Issue",
      type: "website",
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
    },
  };
}
