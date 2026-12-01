import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/observability/events", () => ({ trackReportShared: vi.fn() }));
vi.mock("@/lib/share", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/share")>()),
  setBadge: vi.fn(),
}));

import { badgeMarkdown } from "@/lib/badge";
import { setBadge } from "@/lib/share";
import { trackReportShared } from "@/observability/events";

import { BadgeDialog } from "../badge-dialog";

const SNIPPET = badgeMarkdown("Shaan-alpha");

function show(enabled: boolean, onEnabledChange = vi.fn()) {
  return {
    onEnabledChange,
    ...render(
      <BadgeDialog
        open
        onOpenChange={vi.fn()}
        login="Shaan-alpha"
        analysisId={7}
        enabled={enabled}
        onEnabledChange={onEnabledChange}
      />,
    ),
  };
}

beforeEach(() => {
  vi.mocked(setBadge).mockReset();
  vi.mocked(trackReportShared).mockClear();
});
afterEach(() => vi.restoreAllMocks());

describe("BadgeDialog", () => {
  it("turns the badge on, and says so", async () => {
    vi.mocked(setBadge).mockResolvedValue(undefined);
    const { onEnabledChange } = show(false);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Turn on my badge" })));

    expect(setBadge).toHaveBeenCalledWith(7, true);
    expect(onEnabledChange).toHaveBeenCalledWith(true);
    expect(screen.getByRole("status")).toHaveTextContent("Your badge is on.");
  });

  it("turns it off, and says so", async () => {
    vi.mocked(setBadge).mockResolvedValue(undefined);
    const { onEnabledChange } = show(true);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Turn off my badge" })));

    expect(setBadge).toHaveBeenCalledWith(7, false);
    expect(onEnabledChange).toHaveBeenCalledWith(false);
    expect(screen.getByRole("status")).toHaveTextContent("Your badge is off.");
  });

  it("keeps focus on the toggle while it works", async () => {
    let finish!: () => void;
    vi.mocked(setBadge).mockReturnValue(new Promise<void>((resolve) => (finish = resolve)));
    show(false);
    const toggle = screen.getByRole("button", { name: "Turn on my badge" });
    toggle.focus();

    fireEvent.click(toggle);

    expect(toggle).toHaveAttribute("aria-disabled", "true");
    expect(toggle).not.toBeDisabled();
    fireEvent.click(toggle);
    expect(setBadge).toHaveBeenCalledTimes(1);
    await act(async () => finish());
  });

  it("says so when the change fails, and changes nothing", async () => {
    vi.mocked(setBadge).mockRejectedValue(new Error("500"));
    const { onEnabledChange } = show(false);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Turn on my badge" })));

    expect(await screen.findByText("Couldn't turn your badge on. Try again.")).toBeInTheDocument();
    expect(onEnabledChange).not.toHaveBeenCalled();
  });

  // Browsers keep the badge for 5 minutes: a preview address reused after a
  // reload could show the badge's old state beside the new toggle.
  it("asks for the preview at an address no earlier page load used", () => {
    vi.spyOn(Date, "now").mockReturnValue(1_000);
    const first = show(true);
    const before = screen.getByRole("img").getAttribute("src");
    first.unmount();

    vi.spyOn(Date, "now").mockReturnValue(2_000);
    show(true);

    expect(screen.getByRole("img").getAttribute("src")).not.toBe(before);
  });

  it("gives the snippet to paste, and copies it", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    show(true);

    expect(screen.getByRole("textbox", { name: "Markdown for your profile README" })).toHaveValue(SNIPPET);
    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Copy snippet" })));

    expect(writeText).toHaveBeenCalledWith(SNIPPET);
    expect(trackReportShared).toHaveBeenCalledWith({ method: "badge" });
    expect(await screen.findByText("Snippet copied")).toBeInTheDocument();
  });

  it("asks to copy by hand when the clipboard refuses, and records no share", async () => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn().mockRejectedValue(new Error("denied")) },
      configurable: true,
    });
    show(true);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Copy snippet" })));

    expect(
      await screen.findByText("Couldn't copy. Select the snippet and copy it."),
    ).toBeInTheDocument();
    expect(trackReportShared).not.toHaveBeenCalled();
  });

  it("says where the snippet goes, the nightly refresh, and how long turning it off takes", () => {
    show(false);

    const explanation = screen.getByText(/each night/);
    expect(explanation).toHaveTextContent(/profile README/);
    expect(explanation).toHaveTextContent(/about 15 minutes/);
  });
});
