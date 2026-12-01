"use client";

import { createContext, useContext, useRef, useState, type ReactNode, type RefObject } from "react";
import { Menu } from "@base-ui/react/menu";
import { Share2 } from "lucide-react";
import { linkedInShareUrl, shareText, xShareUrl } from "@/lib/share";
import { trackReportShared } from "@/observability/events";
import type { Report } from "@/types";

// Where the menu opens: a report passes a slot inside its <main>, so the open
// menu stays within a landmark; anywhere else it opens in <body>.
export const PopupContainer = createContext<RefObject<HTMLElement | null> | undefined>(undefined);

// Every item is a 44 px row.
export const MENU_ITEM =
  "flex min-h-11 w-full cursor-pointer select-none items-center gap-2 rounded-lg px-3 text-left text-sm text-foreground outline-none data-[highlighted]:bg-white/10";

// The report's one Share control, for every visitor (v1.2.0). `children` adds
// the signed-in owner's items (their snapshot link and README badge), and
// `notice` carries the owner's messages into the same live region.
export function ShareMenu({
  report,
  url,
  children,
  notice,
}: {
  report: Report;
  url: string;
  children?: ReactNode;
  notice?: string;
}) {
  const [status, setStatus] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const popups = useContext(PopupContainer);
  const text = shareText(report);
  // Read when the menu opens, in the browser: the popup never renders on the server.
  const canShareSheet = typeof navigator !== "undefined" && typeof navigator.share === "function";

  function say(message: string) {
    setStatus(message);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setStatus(""), 4000);
  }

  async function copyLink() {
    trackReportShared({ method: "copy" });
    try {
      await navigator.clipboard.writeText(url);
      say("Link copied");
    } catch {
      say(`Couldn't copy. The link is ${url}`);
    }
  }

  async function openShareSheet() {
    trackReportShared({ method: "native" });
    try {
      await navigator.share({ title: text, text, url });
    } catch (error) {
      // Dismissing the sheet is a choice, not a failure.
      if ((error as Error | null)?.name !== "AbortError") {
        say("Couldn't open the share sheet. Copy the link instead.");
      }
    }
  }

  return (
    <div className="flex items-center gap-2">
      <span role="status" aria-live="polite" className="max-w-[16rem] text-xs text-muted-foreground [overflow-wrap:anywhere]">
        {notice || status}
      </span>
      <Menu.Root>
        <Menu.Trigger className="glass glass-hover relative tap-target inline-flex items-center gap-2 rounded-full px-3 py-2 text-sm font-medium">
          <Share2 className="h-4 w-4" aria-hidden="true" />
          Share
        </Menu.Trigger>
        <Menu.Portal container={popups}>
          <Menu.Positioner sideOffset={8} align="end" className="z-50">
            <Menu.Popup className="min-w-56 rounded-xl border border-white/10 bg-zinc-950/95 p-1 shadow-xl backdrop-blur-md">
              <Menu.Item className={MENU_ITEM} onClick={copyLink}>
                Copy link
              </Menu.Item>
              {canShareSheet && (
                <Menu.Item className={MENU_ITEM} onClick={openShareSheet}>
                  Share…
                </Menu.Item>
              )}
              <Menu.LinkItem
                className={MENU_ITEM}
                href={xShareUrl(url, text)}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => trackReportShared({ method: "x" })}
              >
                Post on X
              </Menu.LinkItem>
              <Menu.LinkItem
                className={MENU_ITEM}
                href={linkedInShareUrl(url)}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => trackReportShared({ method: "linkedin" })}
              >
                Post on LinkedIn
              </Menu.LinkItem>
              <Menu.LinkItem
                className={MENU_ITEM}
                href={`/u/${encodeURIComponent(report.username)}/card`}
                onClick={() => trackReportShared({ method: "card" })}
              >
                Share card
              </Menu.LinkItem>
              {children}
            </Menu.Popup>
          </Menu.Positioner>
        </Menu.Portal>
      </Menu.Root>
    </div>
  );
}
