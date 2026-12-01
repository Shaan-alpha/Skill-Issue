import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { SiteFooter } from "../site-footer";

// A page's navigation landmarks need distinct names: /me has its sort links too.
it("names its navigation landmark", () => {
  render(<SiteFooter />);

  expect(screen.getByRole("navigation", { name: "Footer" })).toBeInTheDocument();
});
