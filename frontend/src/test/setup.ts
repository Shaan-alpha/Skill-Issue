import "@testing-library/jest-dom/vitest";
import { vi } from "vitest";

// Browsers mark a cancelled animation's `finished` promise as handled (Web
// Animations, "cancel an animation"); happy-dom rejects it unhandled, so every
// Motion animation cancelled mid-flight on unmount failed the run. Match the
// browser: the promise still rejects for anyone listening to it.
const cancelAnimation = Animation.prototype.cancel;
Animation.prototype.cancel = function cancel(this: Animation) {
  this.finished.catch(() => {});
  cancelAnimation.call(this);
};

// Stub Next 16 Cache Components helpers in vitest. They throw at runtime
// unless `cacheComponents: true` is loaded from `next.config.ts`, which
// vitest does not load. We test the cached functions for their data shape;
// the caching behavior itself is covered by the build + manual smoke.
vi.mock("next/cache", () => ({
  cacheTag: vi.fn(),
  cacheLife: vi.fn(),
  revalidateTag: vi.fn(),
  // Outside a prerender `io()` is an already-fulfilled promise, which React's
  // `use` reads without suspending; Next returns the same shape at request time.
  io: () => Object.assign(Promise.resolve(undefined), { status: "fulfilled", value: undefined }),
}));
