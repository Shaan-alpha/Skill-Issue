import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Report } from "@/types";

vi.mock("@/observability/events", () => ({ trackReportShared: vi.fn() }));

import { trackReportShared } from "@/observability/events";

import { ShareMenu } from "../share-menu";

const LINK = "https://skillissue.tech/u/octocat";
const empty = { points: 0, evidence: [] };
const report: Report = {
  username: "octocat",
  display_name: "The Octocat",
  tier: {
    name: "Student Builder",
    sub_rank: 0,
    band: [20, 35],
    next_tier: "Entry-Level Engineer",
    pts_to_next: 11,
    prev_tier: "Hobbyist",
    pts_above_prev: 4,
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
  total: 24,
  generated_at: "2026-12-02T10:00:00Z",
};
const TEXT = "The Octocat on Skill Issue: Student Builder, 24/100";

function setNavigator(key: "clipboard" | "share", value: unknown) {
  Object.defineProperty(navigator, key, { value, configurable: true, writable: true });
}

function openMenu() {
  render(<ShareMenu report={report} url={LINK} />);
  fireEvent.click(screen.getByRole("button", { name: "Share" }));
}

beforeEach(() => vi.mocked(trackReportShared).mockClear());
afterEach(() => {
  setNavigator("share", undefined);
  setNavigator("clipboard", undefined);
});

describe("ShareMenu", () => {
  it("copies the link and says so", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    setNavigator("clipboard", { writeText });
    openMenu();

    await act(async () => fireEvent.click(screen.getByRole("menuitem", { name: "Copy link" })));

    expect(writeText).toHaveBeenCalledWith(LINK);
    expect(await screen.findByText("Link copied")).toBeInTheDocument();
    expect(trackReportShared).toHaveBeenCalledWith({ method: "copy" });
  });

  it("keeps the link to copy by hand when the clipboard refuses, until dismissed", async () => {
    vi.useFakeTimers();
    setNavigator("clipboard", { writeText: vi.fn().mockRejectedValue(new Error("denied")) });
    openMenu();

    await act(async () => fireEvent.click(screen.getByRole("menuitem", { name: "Copy link" })));
    // Four seconds is too short to select a link on a phone: it stays.
    await act(async () => vi.advanceTimersByTime(30_000));

    expect(screen.getByText("Couldn't copy. Select the link and copy it.")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Link to copy" })).toHaveValue(LINK);
    expect(trackReportShared).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));

    expect(screen.queryByRole("textbox", { name: "Link to copy" })).not.toBeInTheDocument();
    vi.useRealTimers();
  });

  it("clears a confirmation after a few seconds", async () => {
    vi.useFakeTimers();
    setNavigator("clipboard", { writeText: vi.fn().mockResolvedValue(undefined) });
    openMenu();

    await act(async () => fireEvent.click(screen.getByRole("menuitem", { name: "Copy link" })));
    expect(screen.getByText("Link copied")).toBeInTheDocument();
    await act(async () => vi.advanceTimersByTime(4_000));

    expect(screen.queryByText("Link copied")).not.toBeInTheDocument();
    vi.useRealTimers();
  });

  it("offers the share sheet only where the browser has one", () => {
    setNavigator("share", undefined);
    openMenu();

    expect(screen.queryByRole("menuitem", { name: "Share…" })).not.toBeInTheDocument();
  });

  it("opens the share sheet with the person, tier, score and link", async () => {
    const share = vi.fn().mockResolvedValue(undefined);
    setNavigator("share", share);
    openMenu();

    await act(async () => fireEvent.click(screen.getByRole("menuitem", { name: "Share…" })));

    expect(share).toHaveBeenCalledWith({ title: TEXT, text: TEXT, url: LINK });
    expect(trackReportShared).toHaveBeenCalledWith({ method: "native" });
  });

  it("says nothing, and records nothing, when the share sheet is dismissed", async () => {
    setNavigator("share", vi.fn().mockRejectedValue(new DOMException("cancelled", "AbortError")));
    openMenu();

    await act(async () => fireEvent.click(screen.getByRole("menuitem", { name: "Share…" })));

    expect(screen.getByRole("status")).toBeEmptyDOMElement();
    expect(trackReportShared).not.toHaveBeenCalled();
  });

  it("links to X's and LinkedIn's share pages in a new tab", () => {
    openMenu();

    const x = screen.getByRole("menuitem", { name: "Post on X" });
    const linkedIn = screen.getByRole("menuitem", { name: "Post on LinkedIn" });
    expect(x).toHaveAttribute(
      "href",
      `https://x.com/intent/post?text=${encodeURIComponent(TEXT)}&url=${encodeURIComponent(LINK)}`,
    );
    expect(linkedIn).toHaveAttribute(
      "href",
      `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(LINK)}`,
    );
    for (const link of [x, linkedIn]) {
      expect(link).toHaveAttribute("target", "_blank");
      expect(link.getAttribute("rel")).toContain("noopener");
    }

    fireEvent.click(x);
    expect(trackReportShared).toHaveBeenCalledWith({ method: "x" });
  });

  it("links to the share card", () => {
    openMenu();

    const card = screen.getByRole("menuitem", { name: "Share card" });
    expect(card).toHaveAttribute("href", "/u/octocat/card");

    fireEvent.click(card);
    expect(trackReportShared).toHaveBeenCalledWith({ method: "card" });
  });

  it("shows more items for the signed-in owner when given them", () => {
    render(
      <ShareMenu report={report} url={LINK}>
        <div role="menuitem">Owner item</div>
      </ShareMenu>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Share" }));

    expect(screen.getByRole("menuitem", { name: "Owner item" })).toBeInTheDocument();
  });
});
