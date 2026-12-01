"use client";

import { useState } from "react";
import { Menu } from "@base-ui/react/menu";
import { BadgeDialog } from "@/components/badge-dialog";
import { RevokeSnapshotDialog } from "@/components/revoke-snapshot-dialog";
import { MENU_ITEM, ShareMenu, useShareNotice } from "@/components/share-menu";
import { useSession } from "@/lib/auth";
import { createSnapshot, revokeSnapshot, snapshotUrl } from "@/lib/share";
import { trackShareToggled } from "@/observability/events";
import type { OwnAnalysis, Report } from "@/types";

// Starts a clipboard write now, for text still on its way. WebKit allows a
// write only if it starts during the tap, so awaiting the text first fails
// there (card-actions.tsx learnt the same); without ClipboardItem, it writes
// once the text arrives.
function startCopy(text: Promise<string>): Promise<void> {
  const copied =
    typeof ClipboardItem !== "undefined" && typeof navigator.clipboard?.write === "function"
      ? navigator.clipboard.write([
          new ClipboardItem({
            "text/plain": text.then((t) => new Blob([t], { type: "text/plain" })),
          }),
        ])
      : text.then((t) => navigator.clipboard.writeText(t));
  copied.catch(() => {}); // awaited later, or not at all if creating failed
  return copied;
}

// The Share menu for a signed-in viewer with a saved analysis of this profile
// (v1.2.0): its public link and, on their own report, the README badge. It
// wraps the menu rather than living inside it: a menu unmounts its items when
// it closes, and the dialogs those items open must outlive it. It reads the
// session, so its caller renders it inside a Suspense boundary.
export function OwnerShare({ report, url, own }: { report: Report; url: string; own: OwnAnalysis }) {
  const session = useSession();
  const notices = useShareNotice();
  const { say } = notices;
  const [state, setState] = useState(own);
  const [revoking, setRevoking] = useState(false);
  const [badgeOpen, setBadgeOpen] = useState(false);

  if (!session) return <ShareMenu report={report} url={url} />;

  const ownProfile = session.user.login.toLowerCase() === report.username.toLowerCase();
  // Live comes from is_public: a revoked link keeps its slug.
  const liveSlug = state.isPublic ? state.shareSlug : null;

  async function copy(slug: string) {
    const link = snapshotUrl(slug);
    try {
      await navigator.clipboard.writeText(link);
      say("Public link copied");
    } catch {
      say("Couldn't copy. Select the link and copy it.", link);
    }
  }

  async function create() {
    const created = createSnapshot(state.id);
    const copied = startCopy(created.then(({ share_slug }) => snapshotUrl(share_slug)));
    let slug: string;
    try {
      ({ share_slug: slug } = await created);
    } catch {
      say("Couldn't create the public link. Try again.");
      return;
    }
    setState((s) => ({ ...s, isPublic: true, shareSlug: slug }));
    trackShareToggled({ now: "public" });
    try {
      await copied;
      say("Public link created and copied");
    } catch {
      say("Public link created. Select it and copy it.", snapshotUrl(slug));
    }
  }

  async function revoke() {
    setRevoking(false);
    try {
      await revokeSnapshot(state.id);
    } catch {
      // A failed revoke leaves the link public; saying "revoked" would mislead.
      say("Couldn't revoke the link. It's still public, so try again.");
      return;
    }
    setState((s) => ({ ...s, isPublic: false }));
    trackShareToggled({ now: "private" });
    say("Public link revoked");
  }

  return (
    <>
      <ShareMenu report={report} url={url} notices={notices}>
        {ownProfile && (
          <Menu.Item className={MENU_ITEM} onClick={() => setBadgeOpen(true)}>
            README badge…
          </Menu.Item>
        )}
        <Menu.Separator className="my-1 h-px bg-white/10" />
        <Menu.Group>
          <Menu.GroupLabel className="px-3 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">
            Your saved analysis
          </Menu.GroupLabel>
          {liveSlug ? (
            <>
              <Menu.Item className={MENU_ITEM} onClick={() => copy(liveSlug)}>
                Copy public link
              </Menu.Item>
              <Menu.Item className={MENU_ITEM} onClick={() => setRevoking(true)}>
                Revoke public link…
              </Menu.Item>
            </>
          ) : (
            <Menu.Item className={MENU_ITEM} onClick={create}>
              Create public link
            </Menu.Item>
          )}
        </Menu.Group>
      </ShareMenu>
      <RevokeSnapshotDialog open={revoking} onOpenChange={setRevoking} onConfirm={revoke} />
      {ownProfile && (
        <BadgeDialog
          open={badgeOpen}
          onOpenChange={setBadgeOpen}
          login={report.username}
          analysisId={state.id}
          enabled={state.badgeEnabled}
          onEnabledChange={(on) => setState((s) => ({ ...s, badgeEnabled: on }))}
        />
      )}
    </>
  );
}
