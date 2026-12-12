# about:addons: narrower sidebar and margins at <=480px

- **Suggested Product::Component:** Toolkit :: Add-ons Manager (derive/confirm with `./mach file-info bugzilla-component toolkit/mozapps/extensions/content/aboutaddons.css`)
- **Summary (bug title):** about:addons sidebar takes too much width at 480px and narrower
- **Type / severity guess:** enhancement / S4
- **Status:** ready after screenshots; CSS-only  (readiness: medium)
- **Depends on:** none
- **Filing advice:** File one bug per page, See Also 1579348. Attach before/after screenshots at 361 CSS px.
- **Files:** `toolkit/mozapps/extensions/content/aboutaddons.css`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)

## Description

**Problem.** (Corrected 2026-12-12) BASE only has a `@media (max-width: 950px)` block (narrow sidebar variable) and no 480px block; the patch adds one. At 361 CSS px BASE measures sidebar 103px, #main 228px, moz-page-nav x=40; with the patch 48px / 298px / x=4 (`evidence/device-2026-12-12/`). The older "72px / 274px" numbers came from the fork's phone-copy sheet and are not BASE.

**Fix.** `--sidebar-width: 48px`, small main margins and a smaller `moz-page-nav` margin at <=480px. The committed fork patch (0005) edits `aboutaddons.css` in place;
the live tree moved it to `aboutaddons-phone.css` (needs `jar.mn` + `<link>`), which upstream would not want: file the in-place variant.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- CSS only; widths above the breakpoint are unaffected.

## Testing done / not done

Fork device, headless 361px: #main 274 -> 298px, no overflow (`evidence/notes-fenix-aboutpages.md`). Not tested: long add-on names.

## Tests upstream would want

No upstream tests for narrow layouts; offer before/after screenshots at 361 and 480 CSS px.

## Tracker

Blocks: 1579348, 1579392 (set `blocked=` in the enter_bug URL; 1579392 is RESOLVED INACTIVE, so only 1579348 is a live tracker). Checked 2026-12-12: no dependent of 1579348, 1579392 or 635134 matches this chunk.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1579348](https://bugzilla.mozilla.org/show_bug.cgi?id=1579348) | [meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker | UNCONFIRMED (meta) | tracker for narrow/phone layouts |
| [1579392](https://bugzilla.mozilla.org/show_bug.cgi?id=1579392) | [meta] improve experience for mobile touch screens | RESOLVED INACTIVE | older tracker |
| [1660674](https://bugzilla.mozilla.org/show_bug.cgi?id=1660674) | Make search bar a button when width is smaller in add-ons manager | RESOLVED WONTFIX | upstream declined narrow-width work outside a redesign |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug 1579348
- Steps: Tracker.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Bug 1660674
- Steps: Narrow about:addons: search bar should collapse to a button.
- Observed: Not run; our change does not touch the search bar. Closed WONTFIX: expect pushback on redesign, a small margin tweak may be fine.
- Verdict: **different bug**
- Evidence: bug 1660674

### Our own failure
- Steps: 361px window, about:addons.
- Observed: Sidebar 72px, #main 274px before; 48px / 298px after.
- Verdict: **reproduced earlier on device (not today)**
- Evidence: evidence/notes-fenix-aboutpages.md

## Suggested reviewers

(Add-ons Manager reviewers; verify)

**Verified 2026-12-12 on device (`evidence/device-2026-12-12/`): corrected (see Problem).** The patch applies to HEAD but NOT to `origin/main` (context line `*|*[hidden]{display:none!important}` removed upstream): rebase before filing. Related: 1660674 (WONTFIX, "not outside a bigger redesign"), 1610086 WORKSFORME, 1703487/837008 FIXED. Same 500px-minimum caveat as chunk 09.
**Reviewers (file-info, Herald):** primary `r?#extension-reviewers`; alternate `r?#desktop-theme-reviewers`. Component: Toolkit::Add-ons Manager.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
