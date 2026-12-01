import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import PrivacyPage from "@/app/privacy/page";
import TermsPage from "@/app/terms/page";
import { SiteFooter } from "@/components/site-footer";

describe("legal pages", () => {
  it("privacy page shows its heading and the contact email", () => {
    render(<PrivacyPage />);
    expect(
      screen.getByRole("heading", { name: /privacy policy/i, level: 1 }),
    ).toBeInTheDocument();
    expect(screen.getByText("shaansatsangi.cse@gmail.com")).toBeInTheDocument();
  });

  it("privacy page lists the analytics cookie", () => {
    render(<PrivacyPage />);
    expect(screen.getByText(/analytics cookie/i)).toBeInTheDocument();
  });

  // The page's Changes section promises the date reflects the latest version.
  it("privacy page dates its v1.2.0 revision", () => {
    render(<PrivacyPage />);
    expect(screen.getByText(/Last updated 2026-12-02/)).toBeInTheDocument();
  });

  it("privacy page explains the opt-in README badge", () => {
    render(<PrivacyPage />);
    expect(screen.getByText(/README badge/)).toBeInTheDocument();
  });

  it("terms page shows its heading and the governing law", () => {
    render(<TermsPage />);
    expect(
      screen.getByRole("heading", { name: /terms of service/i, level: 1 }),
    ).toBeInTheDocument();
    expect(screen.getByText(/laws of India/i)).toBeInTheDocument();
  });

  // axe flagged both pages: no main landmark, so screen-reader users had no
  // way to skip straight to the policy text.
  it("each legal page is one main landmark", () => {
    const { unmount } = render(<PrivacyPage />);
    expect(screen.getAllByRole("main")).toHaveLength(1);
    unmount();
    render(<TermsPage />);
    expect(screen.getAllByRole("main")).toHaveLength(1);
  });

  it("footer links to privacy and terms", () => {
    render(<SiteFooter />);
    expect(screen.getByRole("link", { name: /privacy/i })).toHaveAttribute("href", "/privacy");
    expect(screen.getByRole("link", { name: /terms/i })).toHaveAttribute("href", "/terms");
  });
});
