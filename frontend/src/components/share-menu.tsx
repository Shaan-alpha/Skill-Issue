"use client";

import {
  createContext,
  useCallback,
  useContext,
  useRef,
  useState,
  type ReactNode,
  type RefObject,
} from "react";
import { Menu } from "@base-ui/react/menu";
import { Share2 } from "lucide-react";
import { linkedInShareUrl, shareText, xShareUrl } from "@/lib/share";
import { trackReportShared } from "@/observability/events";
import type { Report } from "@/types";

// Where the menu opens: a report passes a slot inside its <main>, so the open
// menu stays within a landmark; anywhere else it opens in <body>.
export const PopupContainerContext = createContext<RefObject<HTMLElement | null> | undefined>(
  undefined,
);

// Every item is a 44 px row; keyboard focus draws an accent outline.
export const MENU_ITEM =
  "flex min-h-11 w-full cursor-pointer select-none items-center gap-2 rounded-lg px-3 text-left text-sm text-foreground outline-none data-[highlighted]:bg-white/10 focus-visible:outline-2 focus-visible:outline-solid focus-visible:-outline-offset-2 focus-visible:outline-accent";

type Notice = { text: string; link?: string };

// The menu's messages, one at a time: the newest wins. One that carries a link
// to copy by hand stays until the next or Dismiss, since four seconds is too
// short to select a link on a phone; the rest clear after four.
export function useShareNotice() {
  const [notice, setNotice] = useState<Notice | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const say = useCallback((text: string, link?: string) => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = link ? null : setTimeout(() => setNotice(null), 4000);
    setNotice({ text, link });
  }, []);
  const dismiss = useCallback(() => {
    if (timer.current) clearTimeout(timer.current);
    setNotice(null);
  }, []);
  return { notice, say, dismiss };
}

export type ShareNotices = ReturnType<typeof useShareNotice>;

// The report's one Share control, for every visitor (v1.2.0). `children` adds
// the signed-in owner's items, and `notices` gives them the same message line.
export function ShareMenu({
  report,
  url,
  children,
  notices,
}: {
  report: Report;
  url: string;
  children?: ReactNode;
  notices?: ShareNotices;
}) {
  const own = useShareNotice();
  const { notice, say, dismiss } = notices ?? own;
  const popups = useContext(PopupContainerContext);
  const text = shareText(report);
  // Read when the menu opens, in the browser: the popup never renders on the server.
  const canShareSheet = typeof navigator !== "undefined" && typeof navigator.share === "function";

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      say("Couldn't copy. Select the link and copy it.", url);
      return;
    }
    trackReportShared({ method: "copy" });
    say("Link copied");
  }

  async function openShareSheet() {
    try {
      await navigator.share({ title: text, text, url });
    } catch (error) {
      // Dismissing the sheet is a choice, not a failure.
      if ((error as Error | null)?.name !== "AbortError") {
        say("Couldn't open the share sheet. Copy the link instead.");
      }
      return;
    }
    trackReportShared({ method: "native" });
  }

  return (
    <>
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
      {/* Fixed at the foot of the screen, like the history page's messages: a
          message never moves the report, wherever the Share button sits. */}
      <div
        role="status"
        aria-live="polite"
        className="pointer-events-none fixed inset-x-4 bottom-6 z-50 mx-auto max-w-md"
      >
        {notice && (
          <div className="pointer-events-auto rounded-2xl border border-white/10 bg-zinc-950/95 p-4 text-sm text-foreground shadow-xl backdrop-blur-md">
            <p>{notice.text}</p>
            {notice.link && (
              <div className="mt-3 flex items-center gap-2">
                <input
                  readOnly
                  value={notice.link}
                  aria-label="Link to copy"
                  onFocus={(e) => e.currentTarget.select()}
                  className="min-h-11 min-w-0 flex-1 rounded-lg border border-white/10 bg-black/40 px-3 font-mono text-xs"
                />
                <button
                  type="button"
                  onClick={dismiss}
                  className="min-h-11 shrink-0 rounded-full border border-white/10 px-4 text-xs font-medium hover:bg-white/10"
                >
                  Dismiss
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}
