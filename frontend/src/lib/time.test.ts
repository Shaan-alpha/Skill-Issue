import { describe, expect, it } from "vitest";

import { analyzedAgo } from "./time";

const NOW = new Date("2026-12-01T12:00:00Z");
const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const before = (ms: number) => new Date(NOW.getTime() - ms).toISOString();

describe("analyzedAgo", () => {
  it.each([
    [20_000, "just now"],
    [MINUTE, "1 minute ago"],
    [5 * MINUTE, "5 minutes ago"],
    [HOUR, "1 hour ago"],
    [3 * HOUR + 10 * MINUTE, "3 hours ago"],
    [30 * HOUR, "yesterday"],
    [4 * DAY + HOUR, "4 days ago"],
  ])("reads %i ms back as %s", (ms, expected) => {
    expect(analyzedAgo(before(ms), NOW)).toBe(expected);
  });

  it("reads a timestamp from a clock running slightly ahead as just now", () => {
    expect(analyzedAgo(before(-30_000), NOW)).toBe("just now");
  });

  it("reads the backend's microsecond timestamps", () => {
    expect(analyzedAgo("2026-12-01T09:59:59.534056Z", NOW)).toBe("2 hours ago");
  });
});
