import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

const signIn = vi.fn();
vi.mock("@/lib/auth", () => ({ signIn: () => signIn() }));

import { SignedOutHistory } from "../signed-out-history";

// A signed-out /me used to redirect home without a word.
describe("SignedOutHistory", () => {
  it("explains the page and offers sign-in", () => {
    render(<SignedOutHistory />);
    expect(screen.getByRole("heading", { name: "Your engineering history" })).toBeInTheDocument();
    expect(
      screen.getByText("Sign in with GitHub to see the analyses you've saved."),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sign in with GitHub" }));
    expect(signIn).toHaveBeenCalledTimes(1);
  });
});
