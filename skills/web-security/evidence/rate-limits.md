# Rate limits and quotas

**Source:** QR-Lab project memory `security-13-holes-check-2026-11-22.md` (lines 11-19, 58-68, 69-74, 80-89, 99-103, 104-128), 2026-11-22; QR-Lab git `c621e86` / merge `25a7ee7` (#82), `e8d9fe6` (#83), `6491698` (#84), `3d36983` (#96, 2026-12-07); SlopRemover git `cbadffd` / merge `76e5c44` (#124).

- KiwiiMenu: `clientAddressFromHeaders` returned the full IPv6 address, "so every per-address limit (sign-in 12, codes 10, guest order 120 / booking 5) is per /128; one /64 gets 2^64 keys". Fixed in that one function (#82, deployed). The live-channel limit had the same bug, fixed in #96 (2026-12-07).
- LeakScan: the same /64 bug in its rate-limit scope; sign-in and sign-up limits keyed by /64 in #124.
- /64 is a floor: a /56 delegation is 256 buckets and a /48 65,536, so keep a per-account or global cap and a bot check behind it; /64 also merges a venue's shared Wi-Fi into one bucket (owner note, §14).
- KiwiiMenu: the guest quota was "charged BEFORE placeOrder/book validates, so failed attempts burn a SHARED quota"; #84 refunds it on failure. #83 gave sign-up and reset email their own budget.
- LeakScan: sign-up link replay ran Argon2 before the existence check (a CPU DoS); fixed with a pre-Argon2 existence check and a sign-up rate limit (#125).
- KiwiiMenu, 2026-12-22: "booking moved" mail had no limit (20 of 20 moves mailed one address in a test) and the contact form allowed 200 a day, against a provider cap of 100 shared with sign-up and reset codes. #112 (merge `feb0640`) caps each sender per recipient, tenant and app so that together they stay under the provider's cap, and counts inside the write's transaction so a refused or failed send costs nothing. A new sender joins that budget or it reopens the hole.
