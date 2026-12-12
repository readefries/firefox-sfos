# New Tab (nova grid): single column and 4-column top sites below the small breakpoint

- **Suggested Product::Component:** Firefox :: New Tab Page (derive/confirm with `./mach file-info bugzilla-component browser/extensions/newtab/content-src/components/Base/_Grid.scss`)
- **Summary (bug title):** New Tab page overflows horizontally at 361 CSS px (three-column nova grid)
- **Type / severity guess:** enhancement / S4
- **Status:** front-end in flux; verify against current newtab before filing  (readiness: low)
- **Depends on:** none
- **Filing advice:** File one bug per page, See Also 1579348. Attach before/after screenshots at 361 CSS px.
- **Files:** `browser/extensions/newtab/content-src/components/Base/_Grid.scss`, `browser/extensions/newtab/content-src/styles/nova/_TopSites.scss`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)

## Description

**Problem.** The nova grid (two 148px sidebars + >=334px content) cannot fit in 361 CSS px: `scrollWidth` 679 vs 361.

**Fix.** Below `$break-point-small` stack sidebars and content and use a 4-column top-sites grid.
**Note:** (Corrected 2026-12-12) the newtab bundle is NOT checked in; the build generates it into the objdir (`./mach newtab bundle` is optional, see `browser/extensions/newtab/AGENTS.md`). The breakpoint is `$break-point-small` = 510px and `browser.nova.enabled` is true and locked in BASE. Device: scrollWidth 361 with the patch, 679 without (`aside.sidebar-inline-end` at L529-R679).

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- CSS only; widths above the breakpoint are unaffected.
- Product team may own the design; bug 2027520 (customize panel below 432px) was closed INVALID because "we don't allow resizing the window below 500px wide".

## Testing done / not done

Not re-verified in this session; the front-end agent is refactoring this concurrently, so the snapshot may be stale.

## Tests upstream would want

No upstream tests for narrow layouts; offer before/after screenshots at 361 and 480 CSS px.

## Tracker

Blocks: 1579348, 1579392 (set `blocked=` in the enter_bug URL; 1579392 is RESOLVED INACTIVE, so only 1579348 is a live tracker). Checked 2026-12-12: no dependent of 1579348, 1579392 or 635134 matches this chunk.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1579348](https://bugzilla.mozilla.org/show_bug.cgi?id=1579348) | [meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker | UNCONFIRMED (meta) | tracker for narrow/phone layouts |
| [1579392](https://bugzilla.mozilla.org/show_bug.cgi?id=1579392) | [meta] improve experience for mobile touch screens | RESOLVED INACTIVE | older tracker |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug 1579348
- Steps: Tracker.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Our own failure
- Steps: 361px window, about:home with nova.
- Observed: scrollWidth 679 vs innerWidth 361.
- Verdict: **reproduced earlier on device (not today)**
- Evidence: evidence/notes-fenix-home.md

## Suggested reviewers

(New Tab Page team; verify)

**Verified 2026-12-12 on device (`evidence/device-2026-12-12/`): corrected (bundle/breakpoint, see Note).** Harness gotcha: Marionette needs `browser.newtabpage.activity-stream.testing.shouldInitializeFeeds=true` and `marionette.prefs.recommended=false`, else about:home is empty. Related: 1497683 FIXED (removed smallest breakpoint), 1979799 FIXED, 1089610/1410442/1200878 WONTFIX, 2027520 INVALID (500px minimum). Expect pushback; ask the newtab team first.
**Reviewers (file-info, Herald):** primary `r?#home-newtab-reviewers-rotation` (blocking Herald group; `#home-newtab-reviewers` also exists); alternate `r?#firefox-desktop-core-reviewers`. Component: Firefox::New Tab Page.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
