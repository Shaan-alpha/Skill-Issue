import Image from "next/image";

// Who shared a snapshot, above its report. A landmark of its own, since it sits
// outside the report's <main>; passing it on is the Share menu's job (v1.2.0).
export function ShareAttribution({ login, avatarUrl }: { login: string; avatarUrl: string | null }) {
  return (
    <aside
      aria-label="Shared snapshot"
      className="inline-flex items-center gap-2 text-xs text-muted-foreground"
    >
      {avatarUrl ? (
        <Image src={avatarUrl} alt="" width={20} height={20} className="size-5 rounded-full" />
      ) : null}
      <span>
        Shared by <span className="text-foreground">@{login}</span>
      </span>
    </aside>
  );
}
