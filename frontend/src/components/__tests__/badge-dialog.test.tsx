import { act, fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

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
  render(
    <BadgeDialog
      open
      onOpenChange={vi.fn()}
      login="Shaan-alpha"
      analysisId={7}
      enabled={enabled}
      onEnabledChange={onEnabledChange}
    />,
  );
  return onEnabledChange;
}

beforeEach(() => {
  vi.mocked(setBadge).mockReset();
  vi.mocked(trackReportShared).mockClear();
});

describe("BadgeDialog", () => {
  it("turns the badge on", async () => {
    vi.mocked(setBadge).mockResolvedValue(undefined);
    const onEnabledChange = show(false);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Turn on my badge" })));

    expect(setBadge).toHaveBeenCalledWith(7, true);
    expect(onEnabledChange).toHaveBeenCalledWith(true);
  });

  it("turns it off", async () => {
    vi.mocked(setBadge).mockResolvedValue(undefined);
    const onEnabledChange = show(true);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Turn off" })));

    expect(setBadge).toHaveBeenCalledWith(7, false);
    expect(onEnabledChange).toHaveBeenCalledWith(false);
  });

  it("says so when the change fails, and changes nothing", async () => {
    vi.mocked(setBadge).mockRejectedValue(new Error("500"));
    const onEnabledChange = show(false);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Turn on my badge" })));

    expect(await screen.findByText("Couldn't turn your badge on. Try again.")).toBeInTheDocument();
    expect(onEnabledChange).not.toHaveBeenCalled();
  });

  it("gives the snippet to paste, and copies it", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    show(true);

    expect(screen.getByRole("textbox", { name: "Badge snippet" })).toHaveValue(SNIPPET);
    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Copy snippet" })));

    expect(writeText).toHaveBeenCalledWith(SNIPPET);
    expect(trackReportShared).toHaveBeenCalledWith({ method: "badge" });
    expect(await screen.findByText("Snippet copied")).toBeInTheDocument();
  });

  it("asks to copy by hand when the clipboard refuses", async () => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn().mockRejectedValue(new Error("denied")) },
      configurable: true,
    });
    show(true);

    await act(async () => fireEvent.click(screen.getByRole("button", { name: "Copy snippet" })));

    expect(
      await screen.findByText("Couldn't copy. Select the snippet and copy it."),
    ).toBeInTheDocument();
  });

  it("explains the nightly refresh and how long turning it off takes", () => {
    show(false);

    const explanation = screen.getByText(/each night/);
    expect(explanation).toHaveTextContent(/about 15 minutes/);
  });
});
