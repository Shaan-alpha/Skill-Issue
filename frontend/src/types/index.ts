export type TierName =
  | "Hobbyist"
  | "Student Builder"
  | "Entry-Level Engineer"
  | "Professional Developer"
  | "Senior Engineer"
  | "Staff Engineer"
  | "Principal Engineer";

export interface Evidence {
  signal: string;
  detail: string;
  weight: number;
}

// How long a move takes: a profile setting, a small change in a repository,
// real work, or only the calendar (never part of a route).
export type Effort = "minutes" | "hour" | "project" | "time";

// A signal not yet earned, as a move (v1.1.0).
export interface Opportunity {
  signal: string;
  points: number;
  action: string;
  now?: string | null;
  effort: Effort;
  unlocks_at?: TierName | null;
}

export interface ScoreResult {
  points: number;
  max_points: number;
  evidence: Evidence[];
  // Absent on reports stored before v1.1.0.
  missed?: Opportunity[];
}

export interface ScoreBreakdown {
  repo_quality: ScoreResult;
  engineering_maturity: ScoreResult;
  oss_collab: ScoreResult;
  consistency: ScoreResult;
  recruiter_signal: ScoreResult;
  learning_trajectory: ScoreResult;
}

export interface Badge {
  slug: string;
  name: string;
  evidence: string;
}

export interface TierInfo {
  name: TierName;
  sub_rank: number;
  band: [number, number];
  next_tier: TierName | null;
  pts_to_next: number | null;
  prev_tier: TierName | null;
  pts_above_prev: number;
}

export interface RouteStep {
  bucket: keyof ScoreBreakdown;
  opportunity: Opportunity;
}

// The quickest route to the next tier; null at the top tier.
export interface LevelUp {
  target_tier: TierName;
  pts_needed: number;
  route: RouteStep[];
  reaches_target: boolean;
}

export interface Report {
  username: string;
  tier: TierInfo;
  badges: Badge[];
  breakdown: ScoreBreakdown;
  total: number;
  generated_at: string;
  // v1.1.0 fields, absent on reports stored before it.
  display_name?: string | null;
  avatar_url?: string | null;
  level_up?: LevelUp | null;
}

export type NarrativeMode = "roast" | "mentor";

export type Session =
  | { user: { id: number; login: string; name: string | null; avatar_url: string | null } }
  | null;

export interface SavedAnalysis {
  id: number;
  target_login: string;
  is_public: boolean;
  share_slug: string | null;
  badge_enabled: boolean;
  latest_run: {
    total_score: number;
    tier_name: string;
    completed_at: string;
  } | null;
}

export interface MeAnalysesResponse {
  analyses: SavedAnalysis[];
  page: number;
  total: number;
}

// The signed-in viewer's saved analysis of the profile on screen (v1.2.0).
// A snapshot link is live when `isPublic`; a revoked one keeps its slug.
export interface OwnAnalysis {
  id: number;
  isPublic: boolean;
  shareSlug: string | null;
  badgeEnabled: boolean;
}

export interface ShareResponse {
  share_slug: string;
  share_url: string;
}

export interface SharedAnalysisPayload {
  report: Report;
  owner: { login: string; avatar_url: string | null };
  shared_at: string;
}
