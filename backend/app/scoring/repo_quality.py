from datetime import UTC, datetime, timedelta

from app.models import Evidence, Opportunity, Profile, Repo, ScoreResult
from app.scoring.base import count_of, make_result

MAX_POINTS = 30
NINETY_DAYS = timedelta(days=90)


def _majority_gap(have: int, total: int) -> int:
    """How many more of `total` reach the half the majority signals need."""
    return (total + 1) // 2 - have


def _missed(
    profile: Profile, non_fork: list[Repo], inspected: list[Repo], now: datetime
) -> list[Opportunity]:
    """Each signal as a move, with where the profile stands; the caller drops
    the earned ones."""
    moves: list[Opportunity] = []
    if inspected:
        have = sum(1 for repo in inspected if repo.has_readme)
        moves.append(
            Opportunity(
                signal="readme_majority",
                points=6,
                action=f"Add a README to {_majority_gap(have, len(inspected))} more of the "
                "recently pushed repositories",
                now=f"{have} of {len(inspected)} have one",
                effort="hour",
            )
        )
    moves.append(
        Opportunity(
            signal="testing_or_ci",
            points=8,
            action="Set up a CI workflow that runs your tests or linter on one repository",
            effort="hour",
        )
    )
    moves.append(
        Opportunity(
            signal="deployment_hint",
            points=6,
            action="Add a deployment config (Dockerfile, vercel.ts, fly.toml…) to a project",
            effort="hour",
        )
    )
    commits = [repo.last_commit_at for repo in non_fork if repo.last_commit_at is not None]
    moves.append(
        Opportunity(
            signal="recent_activity",
            points=6,
            action="Push a commit to one of your own repositories",
            now=f"last commit {(now - max(commits)).days} days ago" if commits else None,
            effort="hour",
        )
    )
    if non_fork:
        # Ingestion knows every licence; the score counts them only once depth
        # enrichment checked them (Professional Developer and up).
        have = (
            sum(1 for r in non_fork if r.full_name in profile.licensed_repos)
            if profile.licences_checked
            else sum(1 for r in non_fork if r.has_license)
        )
        gap = _majority_gap(have, len(non_fork))
        if gap > 0:  # Below Professional a licensed majority just waits for the tier.
            moves.append(
                Opportunity(
                    signal="license_majority",
                    points=4,
                    action=f"Add a licence to {count_of(gap, 'more repository', 'more repositories')}",
                    now=f"{have} of {len(non_fork)} licensed",
                    effort="hour",
                    unlocks_at=None if profile.licences_checked else "Professional Developer",
                )
            )
    return moves


def score(profile: Profile) -> ScoreResult:
    non_fork = [repo for repo in profile.repos if not repo.is_fork]
    evidence: list[Evidence] = []
    points = 0

    # READMEs are known only where ingestion read the root listing, and a
    # capped repo list holds only the most recently updated repos.
    inspected = [repo for repo in non_fork if repo.root_inspected]
    if inspected:
        readme_ratio = sum(1 for repo in inspected if repo.has_readme) / len(inspected)
        if readme_ratio >= 0.5:
            if profile.repo_list_capped:
                # Pushed first among the listed repos, not across the account.
                scope = (
                    f"the {len(inspected)} most recently pushed of the most recently "
                    "updated non-fork repos"
                )
            elif len(inspected) < len(non_fork):
                scope = f"the {len(inspected)} most recently pushed non-fork repos"
            else:
                scope = "non-fork repos"
            evidence.append(
                Evidence(
                    signal="readme_majority",
                    detail=f"{readme_ratio:.0%} of {scope} have READMEs",
                    weight=6,
                )
            )
            points += 6

    if any(repo.has_tests or repo.has_ci for repo in non_fork):
        evidence.append(
            Evidence(
                signal="testing_or_ci",
                detail="At least one non-fork repo has tests or CI",
                weight=8,
            )
        )
        points += 8

    if any(repo.deployment_hints for repo in non_fork):
        evidence.append(
            Evidence(
                signal="deployment_hint",
                detail="Deployment artifacts are present",
                weight=6,
            )
        )
        points += 6

    now = datetime.now(UTC)
    if any(
        repo.last_commit_at is not None and now - repo.last_commit_at <= NINETY_DAYS
        for repo in non_fork
    ):
        evidence.append(
            Evidence(
                signal="recent_activity",
                detail="At least one non-fork repo has commits in the last 90 days",
                weight=6,
            )
        )
        points += 6

    if non_fork:
        licensed = sum(1 for r in non_fork if r.full_name in profile.licensed_repos)
        if licensed / len(non_fork) >= 0.5:
            listed = (
                "of the most recently updated non-fork repos"
                if profile.repo_list_capped
                else "non-fork repos"
            )
            evidence.append(
                Evidence(
                    signal="license_majority",
                    detail=f"{licensed}/{len(non_fork)} {listed} carry a recognised SPDX license",
                    weight=4,
                )
            )
            points += 4

    # Context row (no points): README size comes free with the root listing.
    readmes = [r.readme_bytes for r in non_fork if r.readme_bytes > 0]
    if readmes:
        average_kb = sum(readmes) / len(readmes) / 1024
        evidence.append(
            Evidence(
                signal="readme_depth",
                detail=f"READMEs average {average_kb:.1f} KB across {len(readmes)} repos",
                weight=0,
            )
        )

    earned = {e.signal for e in evidence}
    missed = [m for m in _missed(profile, non_fork, inspected, now) if m.signal not in earned]
    return make_result(points=points, max_points=MAX_POINTS, evidence=evidence, missed=missed)
