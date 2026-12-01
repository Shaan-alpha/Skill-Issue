import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, vi } from "vitest";
import { CardActions } from "./card-actions";

const writeText = vi.fn(async () => undefined);

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  writeText.mockReset();
});

function withClipboard() {
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText, write: vi.fn(async () => undefined) },
  });
}

describe("CardActions", () => {
  it("renders three actions", () => {
    withClipboard();
    render(
      <CardActions
        imageUrl="/u/octocat/opengraph-image"
        pageUrl="https://x.test/u/octocat"
      />,
    );
    expect(screen.getByRole("button", { name: /copy png/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /download png/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /copy url/i })).toBeInTheDocument();
  });

  it("copies the page URL on Copy URL click", async () => {
    withClipboard();
    render(
      <CardActions imageUrl="/x.png" pageUrl="https://x.test/u/octocat" />,
    );
    fireEvent.click(screen.getByRole("button", { name: /copy url/i }));
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith("https://x.test/u/octocat");
    });
  });

  // WebKit lets a clipboard write through only if it starts during the click;
  // awaiting the image download first made Safari reject every PNG copy.
  // The image therefore goes in as a Promise, inside the click.
  class FakeClipboardItem {
    constructor(public data: Record<string, unknown>) {}
  }

  function withPromiseClipboard() {
    Object.defineProperty(window, "ClipboardItem", {
      configurable: true,
      value: FakeClipboardItem,
    });
    const write = vi.fn(async (items: FakeClipboardItem[]) => {
      await items[0].data["image/png"];
    });
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText, write },
    });
    return write;
  }

  it("writes to the clipboard before the image has downloaded", () => {
    const write = withPromiseClipboard();
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    render(<CardActions imageUrl="/u/octocat/opengraph-image" pageUrl="https://x.test" />);
    fireEvent.click(screen.getByRole("button", { name: /copy png/i }));
    expect(write).toHaveBeenCalledTimes(1);
    const [item] = write.mock.calls[0][0];
    expect(item.data["image/png"]).toBeInstanceOf(Promise);
  });

  it("says the copy failed when the image request fails", async () => {
    withPromiseClipboard();
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({ ok: false, status: 500, blob: async () => new Blob(["oops"]) })),
    );
    render(<CardActions imageUrl="/u/octocat/opengraph-image" pageUrl="https://x.test" />);
    fireEvent.click(screen.getByRole("button", { name: /copy png/i }));
    expect(await screen.findByText("Copy failed")).toBeInTheDocument();
  });

  it("renders Download PNG as a real <a download> with the correct href", () => {
    withClipboard();
    render(
      <CardActions imageUrl="/u/octocat/opengraph-image" pageUrl="https://x.test" />,
    );
    const a = screen.getByRole("link", { name: /download png/i });
    expect(a).toHaveAttribute("href", "/u/octocat/opengraph-image");
    expect(a).toHaveAttribute("download");
  });
});
