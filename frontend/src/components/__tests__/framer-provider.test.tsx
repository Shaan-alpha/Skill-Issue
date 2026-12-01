import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

const motionConfigProps: Array<Record<string, unknown>> = [];

// MotionConfig is replaced only to read the props the provider gives it; the
// rest of framer-motion stays real.
vi.mock("framer-motion", async (importOriginal) => {
  const actual = await importOriginal<typeof import("framer-motion")>();
  return {
    ...actual,
    MotionConfig: ({ children, ...props }: { children: ReactNode }) => {
      motionConfigProps.push(props);
      return <>{children}</>;
    },
  };
});

import { FramerProvider } from "../framer-provider";

// Nothing honoured prefers-reduced-motion: score rings, staggered cards and
// the tier ladder animated for everyone.
describe("FramerProvider", () => {
  it("lets the visitor's reduced-motion setting turn animations off", () => {
    render(
      <FramerProvider>
        <p>content</p>
      </FramerProvider>,
    );
    expect(screen.getByText("content")).toBeInTheDocument();
    expect(motionConfigProps.at(-1)).toMatchObject({ reducedMotion: "user" });
  });
});
