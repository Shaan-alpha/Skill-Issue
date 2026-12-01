"use client";

import { AlertDialog } from "@base-ui/react/alert-dialog";

const BUTTON =
  "relative tap-target inline-flex items-center rounded-full px-4 py-2 text-sm font-medium transition-colors";

// Revoking a snapshot link asks first (F-09): one click used to kill it.
export function RevokeSnapshotDialog({
  open,
  onOpenChange,
  onConfirm,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onConfirm: () => void;
}) {
  return (
    <AlertDialog.Root open={open} onOpenChange={onOpenChange}>
      <AlertDialog.Portal>
        <AlertDialog.Backdrop className="fixed inset-0 z-50 bg-black/60" />
        <AlertDialog.Popup className="fixed left-1/2 top-1/2 z-50 w-[min(28rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 space-y-2 rounded-2xl border border-white/10 bg-zinc-950 p-6 shadow-xl">
          <AlertDialog.Title className="text-lg font-semibold text-white">
            Revoke this link?
          </AlertDialog.Title>
          <AlertDialog.Description className="text-sm text-muted-foreground">
            Anyone who opens it will see a not-found page.
          </AlertDialog.Description>
          <div className="flex justify-end gap-3 pt-4">
            <AlertDialog.Close className={`${BUTTON} border border-border bg-card/60 hover:bg-card/80`}>
              Cancel
            </AlertDialog.Close>
            <button
              type="button"
              onClick={onConfirm}
              className={`${BUTTON} bg-red-600 text-white hover:bg-red-500`}
            >
              Revoke
            </button>
          </div>
        </AlertDialog.Popup>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  );
}
