# SSRF guards for user-URL fetchers

**Source:** QR-Lab project memory `security-13-holes-check-2026-11-22.md` (lines 104-130), 2026-11-22; SlopRemover git `bf3bb3f` (in PR #125, merge `c01d443`); SlopRemover `docs/audits/2026-10-24-product-security-and-market-review.md` line 39.

- LeakScan's scanner guard (`net.ts`) blocked the literal `fe80:` prefix rather than `fe80::/10`, and accepted multicast; `bf3bb3f` masks the full `fe80::/10` and `ff00::/8`. The scanner already used DNS-pinned sockets.
- The review's fact-check adds ULA `fc00::/7`; it was not confirmed whether the guard lacked it (INFERRED).
- Ranges to block on the resolved address (owner list, §14): IPv4 `0/8`, `10/8`, `127/8`, `169.254/16`, `172.16/12`, `192.168/16`, `100.64/10`, `224/4` and above; IPv6 `::`, `::1`, `fc00::/7`, `fe80::/10`, `ff00::/8`, `fec0::/10`, `::ffff:`-mapped, NAT64, 6to4; plus encoded IP forms. Re-check every redirect hop.
- On Workers a socket cannot be pinned, so `fetch` re-resolves after the check; run user-URL fetchers on Node where pinning works.
