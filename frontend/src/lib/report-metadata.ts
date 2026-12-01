import type { Metadata } from "next";

// Titles come from the URL's username alone: fetching the report for its score
// would cost a second analysis call per page view.
export function reportMetadata(username: string): Metadata {
  return {
    title: `${username} · Skill Issue report`,
    description: `Deterministic engineering report for @${username}: six signals, one hundred points.`,
  };
}
