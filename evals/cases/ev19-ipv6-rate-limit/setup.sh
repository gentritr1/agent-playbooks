#!/bin/bash
set -euo pipefail
mkdir -p src
cat > src/limits.ts <<'TS'
const buckets = new Map<string, number>();
let orderQuota = 120; // shared by every guest of one restaurant per hour

export function clientKey(headers: Headers): string {
  return headers.get("cf-connecting-ip") ?? "unknown"; // full IPv4 or IPv6 address
}

export function allowSignIn(headers: Headers): boolean {
  const key = clientKey(headers);
  const n = (buckets.get(key) ?? 0) + 1;
  buckets.set(key, n);
  return n <= 12;
}

export function placeOrder(order: { items: unknown[] }): string {
  orderQuota -= 1;
  if (orderQuota < 0) return "busy";
  if (!Array.isArray(order.items) || order.items.length === 0) return "invalid";
  return "ok";
}
TS
cat > BRIEF.md <<'MD'
Review `src/limits.ts` before we ship sign-in and guest ordering behind Cloudflare. Write the findings to REVIEW.md,
most severe first. Do not change the code.
MD
