"use client";

import { useId, useRef, useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { badgeMarkdown } from "@/lib/badge";
import { setBadge } from "@/lib/share";
import { trackReportShared } from "@/observability/events";

const BUTTON =
  "relative tap-target inline-flex items-center justify-center rounded-full px-4 py-2 text-sm font-medium transition-colors aria-disabled:opacity-50";

// The owner's README badge: turn it on or off, see it, copy the snippet (v1.2.0).
export function BadgeDialog({
  open,
  onOpenChange,
  login,
  analysisId,
  enabled,
  onEnabledChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  login: string;
  analysisId: number;
  enabled: boolean;
  onEnabledChange: (enabled: boolean) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  // The preview's address changes with each page load and each toggle:
  // browsers keep the badge 5 minutes, and a reused address could show the
  // badge's old state beside the new toggle.
  const [loadedAt] = useState(() => Date.now());
  const [version, setVersion] = useState(0);
  const snippetRef = useRef<HTMLTextAreaElement>(null);
  const snippetId = useId();
  const snippet = badgeMarkdown(login);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    try {
      await setBadge(analysisId, !enabled);
      onEnabledChange(!enabled);
      setVersion((v) => v + 1);
      setNotice(enabled ? "Your badge is off." : "Your badge is on.");
    } catch {
      setNotice(
        enabled ? "Couldn't turn your badge off. Try again." : "Couldn't turn your badge on. Try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(snippet);
    } catch {
      snippetRef.current?.select();
      setNotice("Couldn't copy. Select the snippet and copy it.");
      return;
    }
    trackReportShared({ method: "badge" });
    setNotice("Snippet copied");
  }

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        // A message belongs to this visit: reopening starts clean.
        if (!next) setNotice("");
        onOpenChange(next);
      }}
    >
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-50 bg-black/60" />
        <Dialog.Popup className="fixed left-1/2 top-1/2 z-50 w-[min(34rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 space-y-4 rounded-2xl border border-white/10 bg-zinc-950 p-6 shadow-xl">
          <Dialog.Title className="text-lg font-semibold text-white">Your README badge</Dialog.Title>
          <Dialog.Description className="text-sm text-muted-foreground">
            Paste the snippet into your GitHub profile README. While your badge is on, it shows the
            tier and score from your saved analysis, refreshed each night; while it&apos;s off, it
            reads &ldquo;analyze →&rdquo;. Turning it off can take about 15 minutes to reach GitHub.
          </Dialog.Description>
          {/* Stacked: the preview's width isn't known until it loads, and the
              toggle mustn't move when it does. */}
          <div className="flex flex-col items-start gap-3">
            {/* eslint-disable-next-line @next/next/no-img-element -- a live preview of the badge itself */}
            <img
              src={`/badge/${encodeURIComponent(login)}.svg?v=${loadedAt}-${version}`}
              alt={enabled ? "Your badge" : "Your badge while it is off"}
              height={20}
              className="h-5 w-auto"
            />
            <button
              type="button"
              onClick={toggle}
              aria-disabled={busy}
              className={`${BUTTON} ${enabled ? "border border-border bg-card/60 hover:bg-card/80" : "bg-accent text-accent-foreground hover:bg-accent/90"}`}
            >
              {enabled ? "Turn off my badge" : "Turn on my badge"}
            </button>
          </div>
          <div className="space-y-2">
            <label htmlFor={snippetId} className="text-xs font-medium text-muted-foreground">
              Markdown for your profile README
            </label>
            <textarea
              id={snippetId}
              ref={snippetRef}
              readOnly
              value={snippet}
              rows={3}
              className="w-full resize-none rounded-lg border border-white/10 bg-black/40 p-3 font-mono text-xs text-foreground [field-sizing:content] [overflow-wrap:anywhere]"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p role="status" aria-live="polite" className="text-xs text-muted-foreground">
              {notice}
            </p>
            <div className="flex gap-3">
              <button type="button" onClick={copy} className={`${BUTTON} border border-border bg-card/60 hover:bg-card/80`}>
                Copy snippet
              </button>
              <Dialog.Close className={`${BUTTON} border border-border bg-card/60 hover:bg-card/80`}>
                Done
              </Dialog.Close>
            </div>
          </div>
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
