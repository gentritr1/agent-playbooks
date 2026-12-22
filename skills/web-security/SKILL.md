---
name: web-security
description: Before web sign-in, rate limits, tenancy, user-URL fetches, CSP, webhooks, one-time codes, security findings.
---

# Web app security

A finding is a claim until reproduced on the deployed edge.

### SEC-001 · Reproduce a finding against production before fixing it
- **Rule:** Re-run each finding against the deployed app behind its real edge; a local or preview target lacks the edge's headers, bot checks and client-IP proxy.
- **Kind:** fact — edge-dependent findings appear only where there is no edge.
- **Evidence:** KiwiiMenu 2026-11-22: two ARTEX runs on local targets gave 4 findings, all false for prod → [audits](evidence/audits.md)
- **Confidence:** VERIFIED — the edge's rejection of a forged client IP is from a review, not a probe
- **Gate:** each finding in the report names the prod request that reproduced it, or is marked false with the prod response
- **Valid while:** `ctx:web` · behind a CDN edge (Cloudflare, Vercel) · last_validated: 2026-11-22
- **Source:** SEC-001

### SEC-002 · Two reviewers from different model families
- **Rule:** Run a second, independent security review from another model family, framed as a secure-code review of our own app, and reproduce every finding before acting.
- **Kind:** heuristic — goal: catch what one model's blind spots miss; override: stronger case evidence, stated in the report; expires: 2027-02-20
- **Evidence:** 2026-11-22: GPT-6 found 4 real mediums in LeakScan (fixed in #125) and trade-safety gaps in trade-bot, both rated clean by Opus → [audits](evidence/audits.md)
- **Confidence:** VERIFIED — the four LeakScan findings were reproduced and fixed
- **Gate:** the report names both reviewers' models and lists each finding with reproduced / false
- **Valid while:** `ctx:web` · last_validated: 2026-11-22
- **Source:** SEC-002

### SEC-003 · Rate limits key people, not addresses, and spend nothing on failure
- **Rule:** Key IPv6 by /64 plus a per-account or global cap; limit every sign-in, code, 2FA and sign-up path; check per-caller limits before validation and hashing; charge shared quotas only on success.
- **Kind:** invariant — why: one /64 holds 2^64 addresses, and a quota spent by failures is a free denial of service.
- **Evidence:** KiwiiMenu #82 and #96, LeakScan #124: limits keyed per /128; KiwiiMenu #84: failed orders burned a shared quota → [rate-limits](evidence/rate-limits.md)
- **Confidence:** VERIFIED
- **Gate:** a test sends two addresses from one /64 and sees one bucket; a failed attempt leaves the shared quota unchanged; the limit check precedes the hash in the handler
- **Valid while:** `ctx:web` · last_validated: 2026-12-07
- **Source:** SEC-003

### SEC-004 · Every client-supplied id is filtered by the session's owner
- **Rule:** Scope every query that takes a client id, slug or code by the owner from the session, including bulk, publish, restore, duplicate and move paths.
- **Kind:** invariant — why: one unscoped query exposes another tenant's data.
- **Evidence:** KiwiiMenu 2026-11-22: IDOR-safe because `authed()` takes the workspace id from the session → [audits](evidence/audits.md)
- **Confidence:** VERIFIED — one project checked
- **Gate:** a test calls each mutating path with another tenant's id and gets a not-found
- **Valid while:** `ctx:web` · multi-tenant apps · last_validated: 2026-11-22
- **Source:** SEC-004

### SEC-005 · A user-URL fetcher blocks private ranges on the resolved address
- **Rule:** Check the resolved address of every hop against full private, link-local, multicast and mapped ranges, pin the checked address, and re-check each redirect.
- **Kind:** invariant — why: prefix checks miss most of a range, and a re-resolving fetch can be rebound.
- **Evidence:** LeakScan 2026-11-22: the guard blocked literal `fe80:`, not `fe80::/10`; fixed in `bf3bb3f` → [ssrf](evidence/ssrf.md)
- **Confidence:** VERIFIED — the `fc00::/7` and redirect clauses are INFERRED from review, not probed
- **Gate:** a table test rejects one address per range in the evidence list, IPv4 and IPv6, plus a redirect to one
- **Valid while:** `ctx:web` · apps that fetch user URLs · last_validated: 2026-11-22
- **Source:** SEC-005

### SEC-006 · CSP ships report-only and bakes on production first
- **Rule:** Add `script-src` and `default-src` as `Content-Security-Policy-Report-Only`, bake on production with real third parties, then enforce.
- **Kind:** fact — a preview uses sandbox third parties, and Paddle injects an external stylesheet that `'unsafe-inline'` does not cover.
- **Evidence:** KiwiiMenu #85, 2026-11-22: report-only CSP live on prod; `style-src` needed Paddle's CDN → [csp](evidence/csp.md)
- **Confidence:** INFERRED — the enforced policy has not yet run against a live checkout
- **Gate:** the report shows zero violation reports from prod over the bake window, including a sign-in and a live checkout
- **Valid while:** `ctx:web` · Paddle checkout · last_validated: 2026-11-22
- **Source:** SEC-006

### SEC-007 · Uploaded files never run as a page on our origin
- **Rule:** Allow-list upload types on the server (bitmaps, never `image/*` or SVG), and serve stored files with `nosniff` and a `sandbox` CSP, read from the final response.
- **Kind:** invariant — why: an SVG opened from our origin runs as the signed-in user, and site-wide header config can replace a route's CSP.
- **Evidence:** KiwiiMenu #113, 2026-12-22: a stored SVG ran its script while the route's unit test passed → [audits](evidence/audits.md)
- **Confidence:** VERIFIED — reproduced in the built app; new header read on prod
- **Gate:** a scripted SVG is refused, and a stored one does not run when opened in the built app
- **Valid while:** `ctx:web` · apps that store user files · last_validated: 2026-12-22
- **Source:** SEC-007

## Gates before you report done
Each rule's gate above with its result, then the checklists for 18 common app holes, codes, secrets, deps, backups and servers in [audits](evidence/audits.md).

## Not covered / defer to
Webhook signatures: `paddle:paddle-webhooks`. Caching: `vercel-cost-cache`. Monitoring: `data-persistence` (DATA-006).
