"use client";

import { useRef, useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { badgeMarkdown } from "@/lib/badge";
import { setBadge } from "@/lib/share";
import { trackReportShared } from "@/observability/events";

const BUTTON =
  "relative tap-target inline-flex items-center justify-center rounded-full px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50";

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
  // Bumped after each change so the preview fetches the badge afresh.
  const [version, setVersion] = useState(0);
  const snippetRef = useRef<HTMLTextAreaElement>(null);
  const snippet = badgeMarkdown(login);

  async function toggle() {
    setBusy(true);
    try {
      await setBadge(analysisId, !enabled);
      onEnabledChange(!enabled);
      setVersion((v) => v + 1);
      setNotice("");
    } catch {
      setNotice(
        enabled ? "Couldn't turn your badge off. Try again." : "Couldn't turn your badge on. Try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    trackReportShared({ method: "badge" });
    try {
      await navigator.clipboard.writeText(snippet);
      setNotice("Snippet copied");
    } catch {
      snippetRef.current?.select();
      setNotice("Couldn't copy. Select the snippet and copy it.");
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-50 bg-black/60" />
        <Dialog.Popup className="fixed left-1/2 top-1/2 z-50 w-[min(34rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 space-y-4 rounded-2xl border border-white/10 bg-zinc-950 p-6 shadow-xl">
          <Dialog.Title className="text-lg font-semibold text-white">Your README badge</Dialog.Title>
          <Dialog.Description className="text-sm text-muted-foreground">
            Your badge shows the tier and score from your saved report, and refreshes each night.
            After you turn it off, it can take about 15 minutes to stop showing them.
          </Dialog.Description>
          <div className="flex flex-wrap items-center gap-3">
            {/* eslint-disable-next-line @next/next/no-img-element -- a live preview of the badge itself */}
            <img
              src={`/badge/${encodeURIComponent(login)}.svg?v=${version}`}
              alt={enabled ? "Your badge" : "Your badge while it is off"}
              height={20}
              className="h-5 w-auto"
            />
            <button
              type="button"
              onClick={toggle}
              disabled={busy}
              className={`${BUTTON} ${enabled ? "border border-border bg-card/60 hover:bg-card/80" : "bg-accent text-accent-foreground hover:bg-accent/90"}`}
            >
              {enabled ? "Turn off" : "Turn on my badge"}
            </button>
          </div>
          <textarea
            ref={snippetRef}
            readOnly
            value={snippet}
            aria-label="Badge snippet"
            rows={3}
            className="w-full resize-none rounded-lg border border-white/10 bg-black/40 p-3 font-mono text-xs text-foreground [overflow-wrap:anywhere]"
          />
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
