import { expect, it } from "vitest";

// Browsers mark a cancelled animation's `finished` promise as handled, so
// cancelling one mid-flight reports nothing; happy-dom rejected it unhandled,
// which failed the run whenever Motion cancelled an animation on unmount.
it("cancelling an animation leaves no unhandled rejection, as in a browser", async () => {
  const unhandled: unknown[] = [];
  const record = (reason: unknown) => unhandled.push(reason);
  process.on("unhandledRejection", record);
  const element = document.createElement("div");
  document.body.append(element);
  try {
    const animation = element.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1000 });
    const finished = animation.finished;
    animation.cancel();
    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(unhandled).toEqual([]);
    await expect(finished).rejects.toMatchObject({ name: "AbortError" });
  } finally {
    process.off("unhandledRejection", record);
    element.remove();
  }
});
