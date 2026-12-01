import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { Session } from "@/types";

const auth = vi.hoisted(() => ({
  session: { user: { id: 1, login: "alice", name: "Alice", avatar_url: null } } as Session,
}));
vi.mock("@/lib/auth", () => ({ useSession: () => auth.session, signIn: vi.fn() }));

import { SaveShareControls } from "../save-share-controls";

describe("SaveShareControls", () => {
  const signedIn = auth.session;
  afterEach(() => {
    auth.session = signedIn;
  });

  // v1.2.0: sharing moved into the header's Share menu; this row only says the
  // report is saved.
  it("says the report is saved, and offers nothing else", () => {
    render(<SaveShareControls />);

    expect(screen.getByText("Saved to your history")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("renders nothing signed out", () => {
    auth.session = null;

    const { container } = render(<SaveShareControls />);

    expect(container).toBeEmptyDOMElement();
  });
});
