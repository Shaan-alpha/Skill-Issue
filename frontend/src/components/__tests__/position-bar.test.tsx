import { render, screen } from "@testing-library/react";
import { LazyMotion, domAnimation } from "framer-motion";
import { describe, expect, it } from "vitest";

import type { TierInfo } from "@/types";
import { PositionBar } from "../position-bar";

const senior: TierInfo = {
  name: "Senior Engineer",
  sub_rank: 87,
  band: [65, 80],
  next_tier: "Staff Engineer",
  pts_to_next: 2,
  prev_tier: "Professional Developer",
  pts_above_prev: 13,
};

const principal: TierInfo = {
  name: "Principal Engineer",
  sub_rank: 100,
  band: [90, 100],
  next_tier: null,
  pts_to_next: null,
  prev_tier: "Staff Engineer",
  pts_above_prev: 10,
};

function renderBar(tier: TierInfo, total: number) {
  return render(
    <LazyMotion features={domAnimation}>
      <PositionBar tier={tier} total={total} />
    </LazyMotion>,
  );
}

describe("PositionBar", () => {
  it("states the tier and the points to the next one, never a second score", () => {
    const { container } = renderBar(senior, 78);
    expect(screen.getByText("Senior Engineer")).toBeInTheDocument();
    expect(screen.getByText("2 pts to Staff Engineer")).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/\/100/);
  });

  it("labels the seven tiers in ladder order", () => {
    renderBar(senior, 78);
    const labels = screen.getAllByTestId("ladder-label").map((el) => el.textContent);
    expect(labels).toEqual(["Hob", "Stu", "Entry", "Pro", "Senior", "Staff", "Principal"]);
  });

  it("puts each tier's label under its own rung", () => {
    // Below sm only the current label is shown; a hidden label gives up its
    // grid cell, so without an explicit column the visible one slid under
    // the first rung (seen in Chrome at 360 px).
    renderBar(senior, 78);
    const labels = screen.getAllByTestId("ladder-label");
    labels.forEach((label, i) => {
      expect(label).toHaveStyle({ gridColumnStart: String(i + 1) });
    });
  });

  it("describes the score and the next tier to assistive technology", () => {
    renderBar(senior, 78);
    const bar = screen.getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "78");
    expect(bar).toHaveAttribute(
      "aria-valuetext",
      "78 points, Senior Engineer, 2 points to Staff Engineer",
    );
  });

  // axe (serious, aria-progressbar-name): a progressbar needs a name of its
  // own; aria-valuetext carries the detail, not the name.
  it("names the ladder for assistive technology", () => {
    renderBar(senior, 78);
    expect(
      screen.getByRole("progressbar", { name: "Position on the tier ladder" }),
    ).toBeInTheDocument();
  });

  it("says Top tier at Principal", () => {
    renderBar(principal, 100);
    expect(screen.getByText("Top tier")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute(
      "aria-valuetext",
      "100 points, Principal Engineer, top tier",
    );
  });
});
