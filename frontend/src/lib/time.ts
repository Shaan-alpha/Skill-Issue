const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

function count(n: number, unit: string): string {
  return `${n} ${unit}${n === 1 ? "" : "s"}`;
}

// "analyzed 2 hours ago": how long since a report was generated. A timestamp
// from a clock running slightly ahead reads as just now.
export function analyzedAgo(generatedAt: string, now: Date): string {
  const ms = now.getTime() - new Date(generatedAt).getTime();
  if (ms < MINUTE) return "just now";
  if (ms < HOUR) return `${count(Math.floor(ms / MINUTE), "minute")} ago`;
  if (ms < DAY) return `${count(Math.floor(ms / HOUR), "hour")} ago`;
  if (ms < 2 * DAY) return "yesterday";
  return `${Math.floor(ms / DAY)} days ago`;
}
