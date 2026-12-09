# Independent oracles: where they re-derive, and where they only agree

**Source:** lomn-web `docs/knowledge/audits/2026-10-07-m1a3-osi-textures-parser-security.md` (defect 3, Lessons); lomn-web `docs/knowledge/web-porting-playbook.md` §8; lomn-web `.superpowers/sdd/2026-10-07-lomn-web-m1a3/progress.md` (Task 3 and Task 5 reviews, Task 8A); lomn-web `.superpowers/sdd/2026-10-07-lomn-web-m1a4/progress.md` (controller decomp check) and `task-4-review.md` (I-1, mutation tables); lomn-web project memory `lomn-toolchain-gotchas.md` (2026-10-07 and 2026-10-08 entries); lomn-web-m2 `docs/osi/natives.md` ("Function extents", lines 429-431, 463), `docs/resume/m2a2-ledger.md` (lines 89, 92, 108), `docs/resume/controller-brief-template.md` line 29, commit `5e59f51` (2026-10-09).

Project: LOMN web port, a C++17 port of a 2001 PC game to native + wasm32 WebGPU, checked against Python oracles written separately from the C++. All three firings are from 2026-10-07.

## Firing 1: a transcribed constant (M1a-3 Task 5)
- The reference implementation and its "independent" A9 oracle both used two FourCC sort ids in big-endian order; the binary stores them so that they read little-endian. Result: 9/123 real areas mis-ordered draws.
- "no test sees it (oracle shares constants, synthetic scene lacks" those ids). The builder had noted the ids "never match"; a reviewer accepted it.
- Found by sweeping the oracle over all 123 areas (96 agree) and reading the exe bytes. Fixed in Task 8A (ids from the exe bytes; `make a9-sweep` 123/123).

## Firing 2: a mismatch explained away (M1a-3 Task 3)
- 32-bit push literals were decoded unsigned: a `cond ? int32_t : uint32_t` ternary decays to `uint32_t`, so 65 real colour arguments differed from Python by 2³², and folds were wrong (INT_MIN / −1 gave 0.5).
- "The implementer and the controller had both accepted this mismatch as "the same 32-bit pattern"." The unit test cast through `uint32_t`, so it hid the bug.
- Exposed only by comparing all 8,406 real class.method pairs (7,263 calls), now ctest `osi_all_methods`, 0 mismatches.

## Firing 3: a shared semantic reading (M1a-4 Task 4)
- The oracle and the C++ shim modelled one script-callable native the same way: a scale on true, a no-op on false. The controller's decomp read (executed) shows an overwrite on both branches.
- `make a9-sweep` was 123/123 equal; 29 of the 123 areas' last call takes the "no-op" branch. The in-game effect is UNVERIFIED (call order not yet resolved); the review estimates a 17-20 % brightness difference on those areas if the lights are active.
- Reviewer's detection rule: "for every "INFERRED never happens" in an oracle, grep the real data for that case before accepting it." Memory's brief update: oracle work needs a decomp citation per modelled native and a count of real call sites per branch.

## What re-derivation buys (M1a-4 Task 4 review, executed)
- Every constant the oracle cites was re-read from the exe's `.rdata` with the reviewer's own PE section mapper and matched.
- Of 9 C++ shim mutations, 2 (the intensity knee 0.9 -> 1.0 and swapped `atan2` arguments) passed the synthetic-only oracle and were caught only by the real-data oracle, which needs the game files.
- The camera is the one honest exception: a transliteration of the C++ (the spec defines no camera), disclosed as such.

## Firing 4: a census bounded by the decompiler's size (M2a-2 Task 2a, 2026-10-09)
- The decomp gave `GcAreaLoader::LoadArea` (0x4fedd0) a `size` of 7,431 bytes, ending at 0x500ad7. The function runs to `ret 0xc` at 0x500fe4; the next starts at 0x500ff0.
- A census of exception-swallowing blocks used decomp bounds and missed a third one, LoadHives (call at 0x500c0b). A blind review (finding C-1) caught it; REQUEST CHANGES.
- Fix (`5e59f51`): each instruction is owned by the preceding function start in the union of decomp and `.exc` starts, read from the objdump listing (EXECUTED). 358 functions have a direct `call` past their decomp `size`. The true-extent census gives 5 caught VM sites (3 LoadArea blocks + `_WinMain` + `SetUpScripting`).
- Earlier sign (memory, 2026-10-08): a fixed disassembly window (start+0x200) overran handler 0x75 into 0x64 and put a false premise into a brief; decomp `size` was short for 0x18 and 0x1a too. The ledger records this as the second occurrence.
- Same family as firings 1-3: the decompiler's reading is shared by every party that trusts it; the binary is the independent source.
