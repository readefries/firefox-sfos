# GTK/Wayland: do not roll up menus when keyboard focus moves from the toplevel to a popup

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component widget/gtk/nsWindow.cpp`)
- **Summary (bug title):** [Wayland] Touching a menu closes it before the tap arrives, because focus moves to the popup and the toplevel gets focus-out
- **Type / severity guess:** defect / S3
- **Status:** not reproduced on device (2026-12-12): no keyboard focus transfer on touch; pref neutral  (readiness: low)
- **Depends on:** 04-wayland-popup-touch-redirect
- **Filing advice:** File together with 04 as a second patch of the same bug, after verification.
- **Files:** `widget/gtk/nsWindow.cpp`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)
`evidence/live-snapshot.diff` is the newer, pref-gated form of the same code from the live tree (including the new untracked file).


## Description

**Problem.** lipstick moves keyboard focus to a popup as soon as it is touched. `nsWindow::OnContainerFocusOutEvent` then calls
`RollupAllMenus()` for the toplevel's focus-out, closing the menu before the tap is delivered.

**Fix (as shipped).** Skip `RollupAllMenus()` on Wayland when an open rollup widget exists (`popupHasFocus`). The live tree has a more precise
version (`RollupMenusUnlessPopupFocused`: wait 100 ms, then roll up only if neither the toplevel nor an open popup has focus), behind a pref.

**Caveat.** The shipped version suppresses the rollup whenever any popup is open, so a real focus loss no longer closes menus; propose the delayed version.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Menus may stay open on real focus loss (simple version); 100 ms latency (delayed version). Interacts with 1508608's rollup-on-touch logic.

## Testing done / not done

Compiles. On device: not reproduced (see Reproduction); the pref is neutral under real touch.

## Tests upstream would want

Manual only (compositor behaviour).

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1508608](https://bugzilla.mozilla.org/show_bug.cgi?id=1508608) | [Wayland][touch] Addon popups and context menus do not close when clicked away using touch controls | RESOLVED FIXED | opposite direction |
| [1633989](https://bugzilla.mozilla.org/show_bug.cgi?id=1633989) | [Wayland] Popup issues tracker | NEW | tracker |

## Reproduction of related bugs

Verified 2026-12-12 (second pass, 11:30-11:50 CET) on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick, screen unlocked) with the dev copy ~/ffsfos, libxul.so mtime 2026-12-12 11:11:19 (the refactored, pref-gated build: all gating prefs exist and were toggled at runtime), run visible (non-headless), Marionette on 2858. Touch input is real: `tools/tap.py` writes input_event structs to the touchscreen evdev node (/dev/input/event5, group input, writable by defaultuser) and lipstick delivers them as wl_touch to the app (physical y = surface y + 67 for the lipstick status strip).

### Bug 1508608
- Steps: See chunk 04.
- Observed: About closing menus; ours about closing them too early.
- Verdict: **different bug**
- Evidence: -

### Our own failure
- Steps: exp0405v-popup-touch.py (part 05): open an arrow panel with an inert label, real touch on the label, widget.wayland.keep-popups-on-focus-transfer false/true, repeated twice; wl_keyboard enter/leave watched in WAYLAND_DEBUG.
- Observed: Panel stays open after the tap with the pref false and true (4/4). The Wayland log contains a single wl_keyboard.enter (at startup, toplevel) and no enter/leave around any tap, because lipstick sends touches to the toplevel and never gives the popup keyboard focus; the OnContainerFocusOutEvent path is not reached. The premise of the chunk (focus moves to a tapped popup) did not hold in this setup, with the 04 redirect on.
- Verdict: **not reproduced**: no focus transfer observed**
- Evidence: evidence/visible-popup-touch-2026-12-12.log (shared with 04)

## Suggested reviewers

Primary `r?stransky`; alternates `r?emilio`, `r?#gtk-reviewers`. Submit together with chunk 04 as a two-patch stack.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::Widget: Gtk**.

## Verification 2026-12-12

Verdict: **not reproduced**: with real touches (redirect on) no wl_keyboard.enter/leave occurs, panels stay open with `widget.wayland.keep-popups-on-focus-transfer` false and true (4/4). Neither needed nor harmful here; do not file unless a case with an actual focus transfer is found (e.g. pointer/mouse input, or a different lipstick version).

## Retest 2026-12-16 (real touch, ~/ffsfos-glx series build, WAYLAND_DEBUG=1)

Matrix: `widget.wayland.redirect-touch-to-popup` (04) F/T x `widget.wayland.keep-popups-on-focus-transfer` (05) F/T, scenarios (a) app menu item tap, (b) long-press context menu + item tap, (c) `<select>` dropdown, (d) URL bar + OSK typing/suggestions, (e) typing after dismissing a popup. Evidence: `evidence/retest-2026-12-16/` (run-r0..r3.log, dbg-e2-controls.txt); harness `ext/tools/exp05re*`.

- **Verdict unchanged: not reproduced.** Zero wl_keyboard enter/leave events in any scenario and config; results are identical for keep-popups false and true. lipstick never moves keyboard focus to a touched popup, so `OnContainerFocusOutEvent` is not reached.
- **Relation to 04:** 04's redirect decides (a) and (b): redirect off, the item tap is ignored (tabs 1->1, menu stays open); redirect on, tabs 1->2 and the menu closes. 05 changes nothing in either state. 05's premise (focus moves to the popup) never occurs, so it is not needed on top of 04.
- (c) `<select>` works in all 4 configs (even redirect off); (d) the urlbar view is an in-window panel (not an xdg_popup) and keyboard focus stays in the URL field.
- Unrelated side observations (config-independent, no focus events): after a long-press context menu (also when closed with hidePopup()), the next typing into a page input via the OSK is dropped, while app menu and select are fine; OSK-committed text does not open the urlbar suggestions view.
- Recommendation: do not file, do not combine with 04; file 04 alone.

## Blocks

Blocks: 1579348, 635134, 1633989, 1579392 (1579348 Linux-phones tracker; 635134 Wayland port; 1633989 Wayland popup tracker; 1579392 mobile-touch tracker, which is RESOLVED INACTIVE: reopen or skip it at filing time). `enter_bug_url` carries `blocked=`.

Open dependents of those trackers checked 2026-12-12 for existing matches: 1820138 [Wayland] Bookmarks popup: parent popup may be focused/operated (open; closest match to our focus-transfer problem, check before filing).

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
