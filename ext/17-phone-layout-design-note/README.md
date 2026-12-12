# Phone layout (browser.window.phone-layout): design note

- **Suggested Product::Component:** Firefox :: Theme (derive/confirm with `./mach file-info bugzilla-component patches/firefox/0004-phone-layout-ui.patch`)
- **Summary (bug title):** (not for filing) Fork-only phone UI: bottom toolbar, trimmed menu, narrow panels
- **Type / severity guess:** enhancement / S4
- **Status:** downstream design; not for filing  (readiness: n/a)
- **Depends on:** none
- **Filing advice:** Do not file. Reusable generic pieces were split into chunks 07-13.
- **Files:** `patches/firefox/0004-phone-layout-ui.patch`, `patches/firefox/0006-fenix-style-ui.patch (UI parts)`
- No patch (design note).

## Description

**Scope.** Pref `browser.window.phone-layout` (false in `firefox.js`, true in `rpm/sfos.js`) switches desktop Firefox to a phone layout: zero window min width,
hidden tab strip with buttons in the nav bar, hidden window buttons, nav bar anchored at the bottom, full-width bottom-sheet panels.

**Where.** `patches/firefox/0004` and `0006`; the live tree is being restructured into `PhoneLayout.sys.mjs` + `phone-layout.css`.

**Upstream stance.** Bug 1579348 discussion: desktop UI is not designed for phones; a design effort is needed first. Nothing to file.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

n/a

## Testing done / not done

See notes/mobileui.md, notes/fenix-toolbar.md.

## Tests upstream would want

n/a

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1579348](https://bugzilla.mozilla.org/show_bug.cgi?id=1579348) | [meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker | UNCONFIRMED (meta) | where the discussion lives |
| [1660674](https://bugzilla.mozilla.org/show_bug.cgi?id=1660674) | Make search bar a button when width is smaller in add-ons manager | RESOLVED WONTFIX | indicates upstream stance |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug 1579348
- Steps: Tracker.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Bug 1660674
- Steps: Narrow add-ons search bar.
- Observed: Not run; WONTFIX.
- Verdict: **not applicable**
- Evidence: -

## Suggested reviewers

n/a (design note, never file). Chunks 09-13 carry the actual reviewers.

**2026-12-12:** note's claims for the narrow about: pages were checked on device (see chunks 09-13); upstream's stated minimum window width is ~500px (bug 2027520).

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
