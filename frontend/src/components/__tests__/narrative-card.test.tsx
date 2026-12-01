import { render, screen } from "@testing-library/react";
import { LazyMotion, domAnimation } from "framer-motion";
import { describe, expect, it, vi } from "vitest";

// The stream opens an EventSource; the heading under test doesn't need it.
vi.mock("../narrative-stream", () => ({ NarrativeStream: () => null }));
vi.mock("@/observability/events", () => ({ trackModeToggled: vi.fn() }));

import { NarrativeCard } from "../narrative-card";

describe("NarrativeCard", () => {
  // The "AI" chip sat inside the heading, so its accessible name read
  // "Executive OverviewAI".
  it("names its heading Executive Overview", () => {
    render(
      <LazyMotion features={domAnimation}>
        <NarrativeCard username="octocat" />
      </LazyMotion>,
    );
    expect(
      screen.getByRole("heading", { level: 2, name: "Executive Overview" }),
    ).toBeInTheDocument();
  });
});
