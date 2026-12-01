import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { OwnAnalysis, Report, Session } from "@/types";

const auth = vi.hoisted(() => ({
  session: { user: { id: 1, login: "shaan-alpha", name: "Shaan", avatar_url: null } } as Session,
}));
vi.mock("@/lib/auth", () => ({ useSession: () => auth.session, signIn: vi.fn() }));
vi.mock("@/observability/events", () => ({
  trackReportShared: vi.fn(),
  trackShareToggled: vi.fn(),
}));
vi.mock("@/lib/share", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/share")>()),
  createSnapshot: vi.fn(),
  revokeSnapshot: vi.fn(),
  setBadge: vi.fn(),
}));

import { createSnapshot, revokeSnapshot } from "@/lib/share";

import { OwnerShare } from "../owner-share";

const URL = "https://skillissue.tech/u/Shaan-alpha";
const SNAPSHOT = "https://skillissue.tech/share/abc123def456";
const empty = { points: 0, evidence: [] };

function report(username = "Shaan-alpha"): Report {
  return {
    username,
    tier: {
      name: "Staff Engineer",
      sub_rank: 20,
      band: [80, 90],
      next_tier: "Principal Engineer",
      pts_to_next: 8,
      prev_tier: "Senior Engineer",
      pts_above_prev: 2,
    },
    badges: [],
    breakdown: {
      repo_quality: { ...empty, max_points: 30 },
      engineering_maturity: { ...empty, max_points: 20 },
      oss_collab: { ...empty, max_points: 15 },
      consistency: { ...empty, max_points: 10 },
      recruiter_signal: { ...empty, max_points: 15 },
      learning_trajectory: { ...empty, max_points: 10 },
    },
    total: 82,
    generated_at: "2026-12-02T10:00:00Z",
  };
}

const LIVE: OwnAnalysis = { id: 7, isPublic: true, shareSlug: "abc123def456", badgeEnabled: false };
const NONE: OwnAnalysis = { id: 7, isPublic: false, shareSlug: null, badgeEnabled: false };

function show(own: OwnAnalysis, username = "Shaan-alpha") {
  render(<OwnerShare report={report(username)} url={URL} own={own} />);
}

function openMenu() {
  fireEvent.click(screen.getByRole("button", { name: "Share" }));
}

async function choose(name: string) {
  await act(async () => fireEvent.click(screen.getByRole("menuitem", { name })));
}

const signedIn = auth.session;
let writeText: ReturnType<typeof vi.fn>;
beforeEach(() => {
  writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  vi.mocked(createSnapshot).mockReset();
  vi.mocked(revokeSnapshot).mockReset();
});
afterEach(() => {
  auth.session = signedIn;
});

describe("OwnerShare: the snapshot link", () => {
  it("creates one, then offers to copy or revoke it", async () => {
    vi.mocked(createSnapshot).mockResolvedValue({ share_slug: "abc123def456", share_url: SNAPSHOT });
    show(NONE);
    openMenu();

    await choose("Create snapshot link");

    expect(createSnapshot).toHaveBeenCalledWith(7);
    openMenu();
    expect(screen.getByRole("menuitem", { name: "Copy snapshot link" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Revoke snapshot link…" })).toBeInTheDocument();
  });

  it("offers to create a revoked link again, never to copy it", () => {
    show({ ...LIVE, isPublic: false });
    openMenu();

    expect(screen.getByRole("menuitem", { name: "Create snapshot link" })).toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "Copy snapshot link" })).not.toBeInTheDocument();
  });

  it("copies a live link again", async () => {
    show(LIVE);
    openMenu();

    await choose("Copy snapshot link");

    expect(writeText).toHaveBeenCalledWith(SNAPSHOT);
    expect(await screen.findByText("Snapshot link copied")).toBeInTheDocument();
  });

  it("asks before revoking, and Cancel keeps the link", async () => {
    show(LIVE);
    openMenu();
    await choose("Revoke snapshot link…");

    expect(screen.getByText("Revoke this link?")).toBeInTheDocument();
    expect(screen.getByText("Anyone who opens it will see a not-found page.")).toBeInTheDocument();
    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Cancel" })));

    expect(revokeSnapshot).not.toHaveBeenCalled();
    openMenu();
    expect(screen.getByRole("menuitem", { name: "Copy snapshot link" })).toBeInTheDocument();
  });

  it("revokes after the confirmation", async () => {
    vi.mocked(revokeSnapshot).mockResolvedValue(undefined);
    show(LIVE);
    openMenu();
    await choose("Revoke snapshot link…");

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Revoke" })));

    expect(revokeSnapshot).toHaveBeenCalledWith(7);
    openMenu();
    expect(screen.getByRole("menuitem", { name: "Create snapshot link" })).toBeInTheDocument();
  });

  it("keeps a link it couldn't revoke, and says so", async () => {
    vi.mocked(revokeSnapshot).mockRejectedValue(new Error("403"));
    show(LIVE);
    openMenu();
    await choose("Revoke snapshot link…");

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Revoke" })));

    expect(
      await screen.findByText("Couldn't revoke the link. It's still public, so try again."),
    ).toBeInTheDocument();
    openMenu();
    expect(screen.getByRole("menuitem", { name: "Copy snapshot link" })).toBeInTheDocument();
  });

  it("says so when creating fails", async () => {
    vi.mocked(createSnapshot).mockRejectedValue(new Error("500"));
    show(NONE);
    openMenu();

    await choose("Create snapshot link");

    expect(await screen.findByText("Couldn't create the snapshot link. Try again.")).toBeInTheDocument();
    openMenu();
    expect(screen.getByRole("menuitem", { name: "Create snapshot link" })).toBeInTheDocument();
  });
});

describe("OwnerShare: the README badge", () => {
  it("is offered on your own report, whatever the login's case", async () => {
    show(NONE, "Shaan-alpha");
    openMenu();

    await choose("README badge");

    expect(screen.getByText("Your README badge")).toBeInTheDocument();
  });

  it("is never offered on someone else's report, while your snapshot items stay", () => {
    auth.session = { user: { id: 2, login: "alice", name: null, avatar_url: null } };
    show(NONE, "octocat");
    openMenu();

    expect(screen.queryByRole("menuitem", { name: "README badge" })).not.toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Create snapshot link" })).toBeInTheDocument();
  });

  it("signed out, the menu has only its public items", () => {
    auth.session = null;
    show(LIVE);
    openMenu();

    expect(screen.getByRole("menuitem", { name: "Copy link" })).toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "README badge" })).not.toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "Copy snapshot link" })).not.toBeInTheDocument();
  });
});
