from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, field_validator

TierName = Literal[
    "Hobbyist",
    "Student Builder",
    "Entry-Level Engineer",
    "Professional Developer",
    "Senior Engineer",
    "Staff Engineer",
    "Principal Engineer",
]

# Where Profile.commit_dates came from: every public repository the user
# committed to, or, when GitHub couldn't report that, a sample of their own
# most recently pushed repositories.
CommitActivityScope = Literal["all_public_repos", "own_recent_repos"]


class TierInfo(BaseModel):
    name: TierName
    sub_rank: int = Field(ge=0, le=100)
    band: tuple[int, int]
    next_tier: TierName | None = None
    pts_to_next: int | None = None
    prev_tier: TierName | None = None
    pts_above_prev: int = 0


class Badge(BaseModel):
    slug: str  # kebab-case stable identifier
    name: str  # display name
    evidence: str  # one-line trigger explanation


class Evidence(BaseModel):
    signal: str
    detail: str
    weight: int


# How much doing a missed signal takes (v1.1.0): a profile setting, a small
# change in a repository, real work, or only the calendar.
Effort = Literal["minutes", "hour", "project", "time"]


class Opportunity(BaseModel):
    """A signal a scorer could have awarded and didn't: the points it is worth,
    the action that earns it and, where known, where the person stands now."""

    signal: str  # the evidence signal id it would earn
    points: int = Field(gt=0)
    action: str  # imperative, neutral wording ("Pin 2 more repositories ...")
    now: str | None = None  # where the person stands ("1 pinned", "8 of 10")
    effort: Effort
    # Set when the signal counts only from this tier up (licences: Professional).
    unlocks_at: TierName | None = None


class ScoreResult(BaseModel):
    points: int = Field(ge=0)
    max_points: int = Field(gt=0)
    evidence: list[Evidence] = Field(default_factory=list)
    # What this bucket didn't award, and how to earn it. Empty on reports
    # stored before v1.1.0.
    missed: list[Opportunity] = Field(default_factory=list)

    @field_validator("points")
    @classmethod
    def _points_le_max(cls, v: int, info: ValidationInfo) -> int:
        max_points = info.data.get("max_points")
        if max_points is not None and v > max_points:
            raise ValueError(f"points {v} > max_points {max_points}")
        return v


class Repo(BaseModel):
    name: str
    full_name: str
    primary_language: str | None
    stars: int
    forks: int
    is_fork: bool
    has_readme: bool
    has_tests: bool
    has_ci: bool
    has_license: bool = False  # a recognised SPDX licence, as the repo list reports it
    # False for repos past ingestion's root-listing limit: their README, tests,
    # CI and deployment flags are unknown, not absent.
    root_inspected: bool = True
    deployment_hints: list[str]  # e.g. ["dockerfile", "vercel"]; deployment artifacts only
    size_kb: int = 0
    readme_bytes: int = 0  # size of the root README file, 0 when there is none
    manifests: list[str] = Field(default_factory=list)  # root dependency manifests
    last_commit_at: datetime | None
    created_at: datetime


class Profile(BaseModel):
    username: str
    # The public name and avatar from GitHub's user record, for the report header.
    display_name: str | None = None
    avatar_url: str | None = None
    bio: str | None
    profile_readme_chars: int  # visible text, HTML comments excluded
    followers: int
    public_repos: int
    languages: dict[str, int]  # language -> bytes
    repos: list[Repo]
    external_prs_merged: int
    external_reviews: int
    external_orgs: set[str] = Field(default_factory=set)
    commit_dates: list[datetime]
    # First lines of the user's own commits, from the commit sample.
    commit_subjects: list[str] = Field(default_factory=list)
    # Set when a repo's commit page came back full: its older commits went
    # unseen, so the history is complete only from this day on.
    commit_history_complete_since: datetime | None = None
    commit_activity_scope: CommitActivityScope = "all_public_repos"
    # Own repos whose commits were sampled, the most recently pushed first.
    commit_sample_repo_count: int = 0
    # Public repos with 10+ commits in the last year; None when unknown.
    substantial_repo_count: int | None = None
    # True when the repo list came back as a full page: `repos` is then the
    # most recently updated slice of the account, not all of it.
    repo_list_capped: bool = False
    account_created_at: datetime
    # Recruiter Signal fields
    pinned_count: int = 0
    company: str | None = None
    blog: str | None = None
    hireable: bool = False
    has_sponsors_listing: bool = False
    is_github_star: bool = False
    is_developer_program_member: bool = False
    # --- depth signals ---
    # licensed_repos, review_avg_comments and cross_repo_contribution_count are
    # set only when the base tier unlocks them; workflow_counts comes from
    # ingestion's workflow probe for every profile.
    licensed_repos: list[str] = Field(default_factory=list)
    workflow_counts: dict[str, int] = Field(default_factory=dict)
    review_avg_comments: int | None = None
    cross_repo_contribution_count: int | None = None
    # Whether GitHub returned the data the external signals come from. When it
    # refuses a query or nulls a heavy field (very active accounts hit its
    # resource limits), ingestion falls back to zero, so a zero there is
    # "unknown", not "none". Recognition (Stars, Sponsors, the Developer
    # Program) arrives beside the merged PRs and can go missing on its own.
    external_prs_known: bool = True
    external_reviews_known: bool = True
    recognition_known: bool = True
    # Set by depth enrichment when licences count for this analysis (the tier
    # before enrichment is Professional or above).
    licences_checked: bool = False


class ScoreBreakdown(BaseModel):
    repo_quality: ScoreResult
    engineering_maturity: ScoreResult
    oss_collab: ScoreResult
    consistency: ScoreResult
    recruiter_signal: ScoreResult
    learning_trajectory: ScoreResult

    def total(self) -> int:
        return (
            self.repo_quality.points
            + self.engineering_maturity.points
            + self.oss_collab.points
            + self.consistency.points
            + self.recruiter_signal.points
            + self.learning_trajectory.points
        )


class RouteStep(BaseModel):
    bucket: str  # a ScoreBreakdown field name, e.g. "oss_collab"
    opportunity: Opportunity


class LevelUp(BaseModel):
    """The cheapest set of moves that reaches the next tier."""

    target_tier: TierName
    pts_needed: int
    route: list[RouteStep]
    # False when even every available move falls short; the rest comes with time.
    reaches_target: bool


class Report(BaseModel):
    username: str
    tier: TierInfo
    badges: list[Badge] = Field(default_factory=list)
    breakdown: ScoreBreakdown
    total: int = Field(ge=0, le=100)
    generated_at: datetime
    # v1.1.0, all optional so reports stored before it still validate.
    display_name: str | None = None
    avatar_url: str | None = None
    level_up: LevelUp | None = None  # None at the top tier
