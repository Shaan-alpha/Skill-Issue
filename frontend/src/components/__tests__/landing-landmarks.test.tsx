import { render, screen, within } from "@testing-library/react";
import { LazyMotion, domAnimation } from "framer-motion";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/",
}));
vi.mock("@/lib/auth", () => ({ useSession: () => null, signIn: vi.fn() }));

import Home from "@/app/page";

// axe flagged the landing page: only the hero sat in <main>, so the example
// profiles, how-it-works and the star prompt were outside every landmark.
describe("landing page landmarks", () => {
  it("puts every section in a single main landmark", () => {
    render(
      <LazyMotion features={domAnimation}>
        <Home />
      </LazyMotion>,
    );
    const mains = screen.getAllByRole("main");
    expect(mains).toHaveLength(1);
    const main = within(mains[0]);
    expect(main.getByRole("heading", { name: "See it in action" })).toBeInTheDocument();
    expect(main.getByRole("heading", { name: "Like it? Star it on GitHub." })).toBeInTheDocument();
  });
});
