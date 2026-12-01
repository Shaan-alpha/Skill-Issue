import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ShareAttribution } from "./share-attribution";

describe("ShareAttribution", () => {
  it("renders a sized image with the GitHub avatar URL", () => {
    const { container } = render(
      <ShareAttribution
        login="octocat"
        avatarUrl="https://avatars.githubusercontent.com/u/583231?v=4"
      />,
    );
    const img = container.querySelector("img");
    expect(img).not.toBeNull();
    expect(img!.getAttribute("width")).toBe("20");
    expect(img!.getAttribute("height")).toBe("20");
    expect(img!.getAttribute("alt")).toBe("");
  });

  it("omits the image when no avatarUrl is provided", () => {
    const { container } = render(<ShareAttribution login="octocat" avatarUrl={null} />);
    expect(container.querySelector("img")).toBeNull();
  });

  // It sits above the report's <main>, so it needs a landmark of its own (axe
  // "region"); the page's Share menu is its only share control (v1.2.0).
  it("names who shared the snapshot, in its own landmark", () => {
    render(<ShareAttribution login="octocat" avatarUrl={null} />);

    const aside = screen.getByRole("complementary", { name: "Shared snapshot" });
    expect(aside).toHaveTextContent("Shared by @octocat");
  });
});
