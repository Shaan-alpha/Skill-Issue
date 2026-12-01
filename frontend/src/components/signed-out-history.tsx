"use client";

import { signIn } from "@/lib/auth";

// What a signed-out visit to /me shows, instead of a silent redirect home.
export function SignedOutHistory() {
  return (
    <main className="container mx-auto max-w-3xl px-6 pb-20 pt-32">
      <h1 className="mb-3 text-3xl font-bold tracking-tight sm:text-4xl">Your engineering history</h1>
      <p className="mb-8 text-muted-foreground">
        Sign in with GitHub to see the analyses you&apos;ve saved.
      </p>
      <button
        type="button"
        onClick={() => signIn()}
        className="inline-flex min-h-11 items-center rounded-full bg-foreground px-5 text-sm font-medium text-background"
      >
        Sign in with GitHub
      </button>
    </main>
  );
}
