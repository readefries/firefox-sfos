# layout: optionally constrain all Wayland popups to the window area

- **Suggested Product::Component:** Core :: XUL (derive/confirm with `./mach file-info bugzilla-component layout/xul/nsMenuPopupFrame.cpp`)
- **Summary (bug title):** [Wayland] Popups can extend off-screen when the compositor does not apply xdg_positioner constraint adjustment
- **Type / severity guess:** defect / S3
- **Status:** need not established on lipstick; reframe or drop  (readiness: medium)
- **Depends on:** none
- **Filing advice:** Only if a failing case is found. Then new bug in Widget: Gtk, See Also 1941237, blocking 1633989.
- **Files:** `layout/xul/nsMenuPopupFrame.cpp`, `modules/libpref/init/StaticPrefList.yaml`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)

## Description

**Problem.** Bug 1941237 (fixed in 142) makes Wayland tooltips always constrain to the window area in layout. `nsMenuPopupFrame::GetConstraintRect`
leaves other popups to the compositor's `xdg_positioner` constraint adjustment. A compositor not applying it would let menus extend beyond a narrow window.
Per notes/mobileui.md lipstick *does* honour it, so the need is not established.

**Fix.** In the Wayland branch of `GetConstraintRect`, also constrain all popups to the window rect when pref
`widget.wayland.constrain-popups-to-window` is true (default false).

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Changes popup placement for every Wayland user if enabled by default; possible double adjustment with the compositor.

## Testing done / not done

Compiles. At 361 CSS px popups fit without the pref (`evidence/notes-mobileui.md`); the pref path is untested.

## Tests upstream would want

`layout/xul/test` popup position tests with a small Wayland window.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1941237](https://bugzilla.mozilla.org/show_bug.cgi?id=1941237) | [wayland] Tooltips not constrained to screen if another popup is open | VERIFIED FIXED in 142 | precedent for tooltips only |
| [1974632](https://bugzilla.mozilla.org/show_bug.cgi?id=1974632) | Tooltips outside of screen when menu is open | RESOLVED DUPLICATE of 1941237 | same |
| [1633989](https://bugzilla.mozilla.org/show_bug.cgi?id=1633989) | [Wayland] Popup issues tracker | NEW | tracker |

## Reproduction of related bugs

Verified 2026-12-12 against the live tree and, where stated, on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick). Device build: dev copy ~/ffsfos on phone, libxul.so built 2026-12-12 09:39:28; older than the pref-gated live tree (has widget.wayland.constrain-popups-to-window and apz.longtap_contextmenu.enabled; the redirect-touch, keep-popups, emulate-fullscreen and dom.meta-viewport.ignore-in-internal-pages prefs are absent, i.e. those chunks run ungated and cannot be toggled off).

### Bug 1941237
- Steps: Hover the hamburger button (tooltip is moved inside the screen); open the menu and hover again: tooltip outside the screen.
- Observed: Not run: fixed in 142, our tree (164) contains the fix, no Wayland desktop session used here. Our case (non-tooltip popups) is different.
- Verdict: **different bug**
- Evidence: bug 1941237

### Our own failure
- Steps: exp06: with widget.wayland.constrain-popups-to-window false vs true, openPopupAtScreen of a 6-item menu at screen (300,100) and a 30-item menu at (20,600) in a 361x765 CSS window; log xdg_positioner traffic.
- Observed: pref=false: positioner sends set_constraint_adjustment(63); lipstick DOES apply it (xdg_popup.configure moved the popup from x=857 to 3, and slid/resized the tall one to y=184, h=2002), both popups end inside the window. pref=true: right popup ends at x=70.35 (right edge 365.4 > 361 window), tall popup at y=-3.85 (top overflow). So layout-side constraining is not required and is marginally worse.
- Verdict: **NOT NEEDED on lipstick: the pref makes placement slightly worse**
- Evidence: evidence/device-popup-constraint-2026-12-12.log

## Suggested reviewers

Primary `r?emilio` (21 of last 40 commits to nsMenuPopupFrame.cpp; authored 1941237); alternates `r?stransky`, `r?#layout-reviewers` (Herald adds it). Note: StaticPrefList.yaml itself is Core::Preferences: Backend.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::XUL**.

## Verification 2026-12-12

Verdict: **verified**.

CORRECTION / CONTRADICTION RESOLVED: rpm/sfos.js says 'lipstick ignores xdg_positioner constraint adjustment' and enables the pref; the device test shows the opposite, matching notes/mobileui.md and this README. Recommendation: do NOT file this chunk, and consider removing the pref from rpm/sfos.js (verify first with the popups the tap-flow produces, e.g. a popup anchored in the corner).

## Blocks

Blocks: 1579348, 635134, 1633989 (1579348 Linux-phones tracker; 635134 Wayland port; 1633989 Wayland popup tracker; 1579392 mobile-touch tracker, which is RESOLVED INACTIVE: reopen or skip it at filing time). `enter_bug_url` carries `blocked=`.

Open dependents of those trackers checked 2026-12-12 for existing matches: 2015614 (extensions popup overflowing the screen mispositioned), 2012468 / 2021245 / 2048560 (move-to-rect / xdg_positioner popup rework) and 1823249; check whether they supersede this chunk.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
