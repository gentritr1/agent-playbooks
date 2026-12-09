# Visibility that depends on an animation completing

**Source:** `~/.claude/CLAUDE.md` §6 red flag "visibility-critical property"; geoguesser-app memory `reduced-motion-delayed-entering-hides-view.md` (2026-09-16); arrows-game memory `shipping-defects-found-2026-09-09.md` (item 3).

- geoguesser-app 2026-09-16, Pixel_8_Pro AVD API 36, QA APK, animator scale 0: HowToPlay's page-1 step icon (`entering={FadeIn.delay(80).duration(260).reduceMotion(ReduceMotion.System)}`, mounted after `onLayout`) was blank on first open in 2 of 4 opens after install (emoji icon) and in 4 of 5 fresh installs (SVG icon). With animations on it was fine 3 of 3. Dropping the `entering` gave 0 of 5 blank.
- The failure hits exactly the players who turned animations off. One screenshot is not proof: count distinct colours in the element's box over several fresh opens (1 = blank).
- arrows-game 2026-09-09: the splash exit paths fired only from a Reanimated completion callback, with no JS timer and no AppState-active fallback (`grep AppState src/` = 0 hits). If the animation never completed, the player stayed on the splash.
- Android pauses JS timers while the app is backgrounded, so a timer fallback also needs an AppState-active check. Review by backgrounding during the animation, not before it.
