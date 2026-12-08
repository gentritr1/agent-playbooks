# Security audits: reproduction, reviewers, tenancy

**Source:** QR-Lab project memory `security-13-holes-check-2026-11-22.md` (lines 35-57 ARTEX runs, 48-57 tenancy, 69-74 Opus audit, 104-130 dual-model audit and fact-check), 2026-11-22; owner's global CLAUDE.md §14 (2026-11-22); LeakScan (SlopRemover repo) PR #125 merge `c01d443`.

## ARTEX on local targets (KiwiiMenu, 2026-11-22)
- Run 1 (target `next dev`): one finding, `/__nextjs_source-map` source disclosure. False for prod: the route returns 404 there (dev-only Next feature).
- Run 2 (prod preview on local workerd, plus IDOR): 3 findings, all false for prod. A sign-in rate bypass and reservation spam both forged `CF-Connecting-IP`, "only possible because the local workerd preview has no Cloudflare edge". A "table code derivable from slug" was our own seed data.
- Total 4 findings, 4 false. The edge rejecting a forged header with 403 / error 1000 comes from the review's fact-check, not from a recorded prod probe (UNVERIFIED).
- The one real bug of that day (IPv6 /64) came from code review, not the scanner.

## Two model families (2026-11-22)
- LeakScan: the two models disagreed; GPT-6 found 4 real mediums that Opus and prior sessions rated clean: 2FA settings flows with no attempt limit; a backup-code consumption race; sign-up link replay forcing Argon2 before the existence check; ReDoS in a scanner header parser. All four fixed in PR #125.
- trade-bot: Opus said clean (a shared secret gates external calls); GPT-6 found trade-safety gaps (a zero-ADR bypass, missing data permitting a trade, a 20 s release against a 180 s accept window). Auth there is an IP allowlist plus a shared secret compared with `compare_digest`, not an HMAC signature.
- Frame the second review defensively ("secure-code review of our own app"); offensive wording can trip a provider's policy (owner note, §14).

## Tenancy
- KiwiiMenu: "IDOR verified SAFE manually"; `authed()` takes the workspace id from the session; later "verified IDOR-safe across the whole data+action layer". LeakScan's tenancy result is not recorded.

## Checklist without a measured firing (owner guidance, §14; UNVERIFIED here)
- Client address only from the header the platform sets (`CF-Connecting-IP` on Workers, `x-vercel-forwarded-for` on Vercel) or the Nth-from-right `X-Forwarded-For` for N trusted hops, never the leftmost; gate it on an env switch, and note per-address limits are off when it is unset.
- CSRF: Origin equals Host on state-changing POSTs. Server decides price, total, limit and ownership.
- Secrets and tokens: at least 32 chars, constant-time compare, never logged, scan git history; decide fail-open or fail-closed per secret, and alert loudly on fail-open.
- Webhooks: verify the signature in constant time before parsing JSON, within the provider's timestamp tolerance (the owner's note gives Paddle's SDK default as 5 s and Stripe's as 300 s; neither was re-read from source here), idempotent, and re-scope plan grants under a row lock.
- One-time and backup codes: consume atomically (a row lock or a `RETURNING`-confirmed update). LeakScan's race was fixed with an atomic jsonb consume (#125). A single-connection test database proves the WHERE guard, not the lock.
- Untrusted parsing: linear parsers, length caps, no backtracking regex on attacker HTML; keep PDF, archive and XML libraries patched (`pip-audit` / OSV) and sandboxed.
