import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HISTORY_MAX_PAGE, HistoryPager, lastPage, parsePage } from "../history-pager";

// /me used to fetch page 1 only: a 21st saved analysis was unreachable.
describe("parsePage", () => {
  it("reads a positive whole page number", () => {
    expect(parsePage("2")).toBe(2);
  });
  it("falls back to page 1 for anything else", () => {
    for (const raw of [undefined, "", "abc", "0", "-3", "2.5", "1e3"]) {
      expect(parsePage(raw)).toBe(1);
    }
  });
});

describe("parsePage on oversized values", () => {
  // An 18-digit ?page= reached the backend, whose offset overflowed Postgres's
  // int64: /me showed its error page. Pages stop at HISTORY_MAX_PAGE, and the
  // page component then redirects anything past the end to the last page.
  it("caps a page number at the ceiling", () => {
    expect(parsePage("10001")).toBe(HISTORY_MAX_PAGE);
    expect(parsePage("999999999999999999")).toBe(HISTORY_MAX_PAGE);
    expect(parsePage("10000")).toBe(10000);
  });
});

describe("lastPage", () => {
  it("counts whole and partial pages, never fewer than one", () => {
    expect(lastPage(45, 20)).toBe(3);
    expect(lastPage(40, 20)).toBe(2);
    expect(lastPage(0, 20)).toBe(1);
  });
});

describe("HistoryPager", () => {
  it("renders nothing when everything fits on one page", () => {
    const { container } = render(<HistoryPager page={1} total={20} pageSize={20} sort="recent" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("shows the range and links both ways from a middle page", () => {
    render(<HistoryPager page={2} total={45} pageSize={20} sort="recent" />);
    expect(screen.getByText("21–40 of 45")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /previous/i })).toHaveAttribute(
      "href",
      "/me?sort=recent&page=1",
    );
    expect(screen.getByRole("link", { name: /next/i })).toHaveAttribute(
      "href",
      "/me?sort=recent&page=3",
    );
  });

  it("has no Next on the last page, and keeps the sort", () => {
    render(<HistoryPager page={3} total={45} pageSize={20} sort="score_desc" />);
    expect(screen.getByText("41–45 of 45")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /next/i })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /previous/i })).toHaveAttribute(
      "href",
      "/me?sort=score_desc&page=2",
    );
  });

  it("has no Previous on the first page", () => {
    render(<HistoryPager page={1} total={45} pageSize={20} sort="recent" />);
    expect(screen.queryByRole("link", { name: /previous/i })).not.toBeInTheDocument();
    expect(screen.getByText("1–20 of 45")).toBeInTheDocument();
  });
});
