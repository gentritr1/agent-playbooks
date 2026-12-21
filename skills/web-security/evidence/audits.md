# Security audits: reproduction, reviewers, tenancy

**Source:** QR-Lab project memory `security-13-holes-check-2026-11-22.md` (lines 35-57 ARTEX runs, 48-57 tenancy, 69-74 Opus audit, 104-130 dual-model audit and fact-check), 2026-11-22; owner's global CLAUDE.md §14 (2026-11-22); LeakScan (SlopRemover repo) PR #125 merge `c01d443`; community server-hardening advice the owner forwarded on 2026-12-21, and the Tailscale and Cloudflare docs read that day (tailnet-lock, device-approval, tailscale-ssh, pqc-key-exchange, cloudflared run parameters) (the last checklist block, none of it measured in our projects).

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

## Hardening checklist from community advice (2026-12-21; UNVERIFIED here)
Our apps run on Vercel, Cloudflare Workers and Containers, and Neon, so these are translated to that stack. An item that catches a real problem becomes a numbered rule with its evidence. Run on 2026-12-21 against KiwiiMenu and LeakScan production: the HTTPS gate passed and the raw production origins returned 404 on both; preview protection was not tested.
- SQL: every query is parameterized. Gate: no string-built SQL in the repo (template or `+` concatenation into a query, `sql.raw` or `unsafe` with a variable); each exception names why its input is not user-controlled.
- Dependencies: scan the lockfile at deploy time (`npm audit --omit=dev` or `osv-scanner`) and block on high or critical; an exception names why the vulnerable path is unreachable. Every container image we ship (a Cloudflare Container counts) runs non-root and gets syft for the SBOM and grype on the final image just before a public deploy.
- Unmaintained packages: a scanner only knows published advisories, so replace a runtime dependency that is deprecated or archived, or record why it stays.
- Secret storage: production secrets live in a secret manager or the platform's secret store, not in plaintext files an AI agent or a cloud-synced folder can reach; agents get test or narrowly scoped keys. Gate: no file with production values in the repo, home, Desktop or synced folders.
- Secret rotation: rotate at once after a leak or a lost device, otherwise on a set schedule; record the date per key. Gate: the new value works on the next real request, and the old one is refused.
- Break-glass access: hosting, DNS, database, registrar, VPN and email accounts use passkeys or 2FA, and each has a second way in stored away from the main device. Gate: the backup way in was used once, with the date.
- Login and activity alerts: new-device or admin logins, bursts of failed logins, and unusual usage or spend reach the owner. Gate: a simulated event arrives (monitor rules: `data-persistence` DATA-006).
- Origin lockdown: when Cloudflare (WAF, Turnstile, rate limits) sits in front, the raw origin (`*.vercel.app`, `*.workers.dev`, preview URLs) must not serve the app, or every edge control is bypassed. Gate: a request to the raw origin URL is blocked or redirected; previews sit behind deployment protection.
- HTTPS: port 80 only redirects; HSTS is set on the production domain. Gate: `curl -sI` on prod shows `Strict-Transport-Security`.
- Dead config: remove unused rewrites, routes, headers and env vars from `vercel.json` / `wrangler.toml` and the platform dashboard; delete an old key's env var when it is rotated.
- Backups: run on a schedule, keep one copy outside the database provider's account (point-in-time restore is short on small plans and goes with the account), and alert when a run is missed. A backup counts only after a restore was tested: on Neon, restore the dump, and separately a point in time, to a branch; compare row counts and the newest timestamp with prod; record the date. Self-managed Postgres: pgBackRest (optionally restic offsite) with the same restore drill.
- Self-hosted boxes only (no project runs one yet), in this order:
  1. Accounts: 2FA on the hosting provider, Tailscale and Cloudflare; least-privilege API tokens.
  2. Users: a non-root sudo user; SSH by key only (keys with a passphrase), `PasswordAuthentication no` and `PermitRootLogin no`.
  3. Tailscale: SSH and admin dashboards reachable only over the tailnet, with ACLs. Tailscale SSH takes port 22 on the Tailscale address only; the normal sshd still answers elsewhere, so the firewall has to block it. Use Tailnet Lock or device approval: the docs say they are mutually exclusive, and Tailnet Lock needs a Personal or Enterprise plan (read 2026-12-21).
  4. Before closing ports: log in once over Tailscale and once through the provider's web console, so a mistake cannot lock you out.
  5. Firewall: the provider's plus the host's (nftables via UFW or firewalld), no public inbound port when Cloudflare Tunnel serves the site. Without a tunnel, only 80/443 and only from Cloudflare's published ranges. Gate: a port scan from outside the tailnet finds nothing else.
  6. Bindings: databases, Redis and admin ports never on a public address or `0.0.0.0`; Docker ports published on `127.0.0.1` (Docker's published ports can bypass UFW); containers run non-root.
  7. Patching: automatic security updates (`unattended-upgrades` on Ubuntu), a daily CVE scan of the host's packages, and a weekly window for the rest and for reboots. After an upgrade a running service can keep the deleted old binary until restarted: check with `needrestart`, or for processes mapping `(deleted)` files, and restart them.
  8. Backups: encrypted before they leave the box, stored off it, with the decryption key kept somewhere else; the restore drill above applies.
  9. Post-quantum encryption: mostly a version check (read 2026-12-21). Tailscale uses a hybrid handshake when both devices run 1.106 or newer; `cloudflared` prefers it by default, and `--post-quantum` refuses to fall back.
  10. Remove unused nginx or Apache entries.
