# layout: optionally constrain all Wayland popups to the window area

- **Suggested Product::Component:** Core :: XUL (derive/confirm with `./mach file-info bugzilla-component layout/xul/nsMenuPopupFrame.cpp`)
- **Summary (bug title):** [Wayland] Popups can extend off-screen when the compositor does not apply xdg_positioner constraint adjustment
- **Type / severity guess:** defect / S3
- **Status:** verified on device 2026-12-12: not needed on lipstick; the pref is slightly harmful  (readiness: medium)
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

Compiles. On device (visible window): pref false vs true compared for app menu, extensions panel, anchored menus, context menu at 5 positions and select dropdowns at 6 positions (see Reproduction).

## Tests upstream would want

`layout/xul/test` popup position tests with a small Wayland window.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1941237](https://bugzilla.mozilla.org/show_bug.cgi?id=1941237) | [wayland] Tooltips not constrained to screen if another popup is open | VERIFIED FIXED in 142 | precedent for tooltips only |
| [1974632](https://bugzilla.mozilla.org/show_bug.cgi?id=1974632) | Tooltips outside of screen when menu is open | RESOLVED DUPLICATE of 1941237 | same |
| [1633989](https://bugzilla.mozilla.org/show_bug.cgi?id=1633989) | [Wayland] Popup issues tracker | NEW | tracker |

## Reproduction of related bugs

Verified 2026-12-12 (second pass, 11:30-11:50 CET) on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick, screen unlocked) with the dev copy ~/ffsfos, libxul.so mtime 2026-12-12 11:11:19 (the refactored, pref-gated build: all gating prefs exist and were toggled at runtime), run visible (non-headless), Marionette on 2858. Touch input is real: `tools/tap.py` writes input_event structs to the touchscreen evdev node (/dev/input/event5, group input, writable by defaultuser) and lipstick delivers them as wl_touch to the app (physical y = surface y + 67 for the lipstick status strip).

### Bug 1941237
- Steps: Hover the hamburger button (tooltip is moved inside the screen); open the menu and hover again: tooltip outside the screen.
- Observed: Not run: fixed in 142, our tree (164) contains the fix, no Wayland desktop session used here. Our case (non-tooltip popups) is different.
- Verdict: **different bug**
- Evidence: bug 1941237

### Our own failure
- Steps: exp06v-visible.py and exp06v-select.py: visible dev copy (window 361x765 CSS), pref false/true; app menu, extensions panel, two anchored 12-item menus, content context menu opened at screen (5,5), (330,5), (5,700), (330,700), (170,380), and select dropdowns at six page positions; popup getOuterScreenRect vs window rect; WAYLAND_DEBUG xdg_positioner/xdg_popup and WidgetPopup logs; lipstick screenshots.
- Observed: pref=false: all popups inside the window (max overflow 0.2 px right, 0.1 px bottom); positioner sent set_constraint_adjustment(61/63) and lipstick moved/resized them (e.g. app menu configure(19,101,994,1644); context menu set_size 855x2272 -> configure 855x2186). pref=true: no positioner (WaylandPopupMovePlain, 41 plain moves); anchored-menu-tl x=-3.85; context menu y=-3.85, h=773 (bottom +4.3) at four positions, right +4.4 at (170,380); app menu, extensions panel, anchored-menu unchanged. Select dropdown: identical for both (x -3.85 or 80.15, inside window).
- Verdict: **NOT NEEDED on lipstick: the pref makes placement slightly worse**
- Evidence: evidence/visible-popups-2026-12-12.log, evidence/visible-select-2026-12-12.log, evidence/popup-move-log-summary-2026-12-12.log, evidence/screenshots/, earlier evidence/device-popup-constraint-2026-12-12.log

## Suggested reviewers

Primary `r?emilio` (21 of last 40 commits to nsMenuPopupFrame.cpp; authored 1941237); alternates `r?stransky`, `r?#layout-reviewers` (Herald adds it). Note: StaticPrefList.yaml itself is Core::Preferences: Backend.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::XUL**.

## Verification 2026-12-12

Verdict: **verified on device (visible window)**: with `widget.wayland.constrain-popups-to-window` false every popup ends inside the 361x765 CSS window (overflow <= 0.2 px) because lipstick applies the xdg_positioner constraint adjustment (it moved popups by hundreds of px, e.g. app menu configure(19,101), context menu resized 2272 -> 2186 px high). With true, layout constraining makes the widget use WaylandPopupMovePlain (no positioner), and popups end up 3.85-4.4 CSS px outside the window: context menu top -3.85 and bottom +4.3, left -3.85, right +4.4 (shadow margin clipped in the screenshots). Select dropdowns and the app menu/extensions panel/anchored menus are identical on/off. Verdict: not needed, slightly harmful; recommend dropping the pref from rpm/sfos.js (and not filing the chunk).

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
