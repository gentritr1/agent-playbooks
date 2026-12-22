# Content Security Policy rollout

**Source:** QR-Lab project memory `security-13-holes-check-2026-11-22.md` (lines 90-103), 2026-11-22; QR-Lab git `b7520f0` (#85).

- KiwiiMenu #85 added `script-src` and `style-src` allow-lists as `Content-Security-Policy-Report-Only`, deployed 2026-11-22 next to the enforced base CSP. The enforce step (move the full policy into the enforced header) waits on a clean 24-48 h bake that includes the sign-in bot check and a live Paddle checkout.
- `style-src` needed Paddle's CDN: Paddle injects an external checkout stylesheet, which `'unsafe-inline'` does not cover.
- `'unsafe-inline'` in `script-src` does not stop injected inline script; it only keeps external scripts out.
- A static-first Next/OpenNext app cannot stamp a per-request nonce into prerendered HTML: allow-list third parties, or use Next's experimental hash CSP (owner note, §14).
- Also: `frame-ancestors`, HSTS with `includeSubDomains` (preload is slow to undo), HTTP to HTTPS redirect.
- A site-wide CSP in framework config can replace a stricter one a route sets for itself (KiwiiMenu's image route, 2026-12-22, SEC-007). Read the final header from the built app or production, not from the handler.
