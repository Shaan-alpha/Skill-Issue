"use client";

import { useRef, useState } from "react";
import { Menu } from "@base-ui/react/menu";
import { BadgeDialog } from "@/components/badge-dialog";
import { RevokeSnapshotDialog } from "@/components/revoke-snapshot-dialog";
import { MENU_ITEM, ShareMenu } from "@/components/share-menu";
import { useSession } from "@/lib/auth";
import { createSnapshot, revokeSnapshot, snapshotUrl } from "@/lib/share";
import { trackShareToggled } from "@/observability/events";
import type { OwnAnalysis, Report } from "@/types";

// The Share menu for a signed-in viewer with a saved analysis of this profile
// (v1.2.0): their snapshot link and, on their own report, the README badge.
// It wraps the menu rather than living inside it: a menu unmounts its items
// when it closes, and the dialogs those items open must outlive it. It reads
// the session, so its caller renders it inside a Suspense boundary.
export function OwnerShare({ report, url, own }: { report: Report; url: string; own: OwnAnalysis }) {
  const session = useSession();
  const [state, setState] = useState(own);
  const [notice, setNotice] = useState("");
  const [revoking, setRevoking] = useState(false);
  const [badgeOpen, setBadgeOpen] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  if (!session) return <ShareMenu report={report} url={url} />;

  const ownProfile = session.user.login.toLowerCase() === report.username.toLowerCase();
  // Live comes from is_public: a revoked link keeps its slug.
  const live = state.isPublic && state.shareSlug !== null;

  function say(message: string) {
    setNotice(message);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setNotice(""), 4000);
  }

  async function copy(slug: string, copied: string) {
    try {
      await navigator.clipboard.writeText(snapshotUrl(slug));
      say(copied);
    } catch {
      say(`Couldn't copy. The link is ${snapshotUrl(slug)}`);
    }
  }

  async function create() {
    try {
      const { share_slug } = await createSnapshot(state.id);
      setState((s) => ({ ...s, isPublic: true, shareSlug: share_slug }));
      trackShareToggled({ now: "public" });
      await copy(share_slug, "Snapshot link created and copied");
    } catch {
      say("Couldn't create the snapshot link. Try again.");
    }
  }

  async function revoke() {
    setRevoking(false);
    try {
      await revokeSnapshot(state.id);
      setState((s) => ({ ...s, isPublic: false }));
      trackShareToggled({ now: "private" });
      say("Snapshot link revoked");
    } catch {
      // A failed revoke leaves the page public; saying "revoked" would mislead.
      say("Couldn't revoke the link. It's still public, so try again.");
    }
  }

  return (
    <>
      <ShareMenu report={report} url={url} notice={notice}>
        {ownProfile && (
          <Menu.Item className={MENU_ITEM} onClick={() => setBadgeOpen(true)}>
            README badge
          </Menu.Item>
        )}
        <div role="separator" className="my-1 h-px bg-white/10" />
        <Menu.Group>
          <Menu.GroupLabel className="px-3 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">
            Snapshot link
          </Menu.GroupLabel>
          {live && state.shareSlug ? (
            <>
              <Menu.Item
                className={MENU_ITEM}
                onClick={() => copy(state.shareSlug as string, "Snapshot link copied")}
              >
                Copy snapshot link
              </Menu.Item>
              <Menu.Item className={MENU_ITEM} onClick={() => setRevoking(true)}>
                Revoke snapshot link…
              </Menu.Item>
            </>
          ) : (
            <Menu.Item className={MENU_ITEM} onClick={create}>
              Create snapshot link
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
