"use client";

import { Check } from "lucide-react";

import { useSession } from "@/lib/auth";

// Tells a signed-in viewer their report is in their history. Sharing lives in
// the header's Share menu (v1.2.0), so this row says only that. It reads the
// session, so its caller gives it its own Suspense boundary.
export function SaveShareControls() {
  const session = useSession();
  if (!session) return null;
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="inline-flex items-center gap-2 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
        <Check className="size-3.5" aria-hidden="true" />
        Saved to your history
      </span>
    </div>
  );
}
