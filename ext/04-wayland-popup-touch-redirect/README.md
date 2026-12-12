# GTK/Wayland: replay touches that land on an open popup as pointer events on the popup

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component widget/gtk/nsWindow.cpp`)
- **Summary (bug title):** [Wayland][touch] Taps on open menus/panels reach the toplevel instead of the popup
- **Type / severity guess:** defect / S3
- **Status:** verified on device 2026-12-12 (real touch): the redirect is needed on lipstick; compositor-specific  (readiness: low)
- **Depends on:** none
- **Filing advice:** Verify on device first. Then file new, blocking 1633989, See Also 1508608/1837626. Do not comment on 1837626 (unconfirmed meta report).
- **Files:** `widget/gtk/nsWindow.cpp`, `widget/gtk/nsWindow.h`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)
`evidence/live-snapshot.diff` is the newer, pref-gated form of the same code from the live tree (including the new untracked file).


## Description

**Problem.** On lipstick (wl_seat v3) a touch on an open `xdg_popup` is reported to the popup's parent with parent coordinates, so Gecko
treats it as a tap on the page below: menu items cannot be tapped and the page may receive clicks under the menu.
Comparable symptoms were reported on Phosh in bug 1837626.

**Fix (as shipped).** In `nsWindow::OnTouchEvent`, for a non-popup Wayland toplevel: on `GDK_TOUCH_BEGIN` look for an open rollup widget
(`GetActiveRollupListener()->GetRollupWidget()` plus the submenu chain) whose GdkWindow contains the root coordinates. If found, replay the
sequence as synthetic `GDK_MOTION_NOTIFY` + `GDK_BUTTON_PRESS/RELEASE` (button 1) on that popup. Popups also return FALSE from `OnTouchEvent`
so GTK synthesises pointer events for touches that do reach a popup.

**Why this may not be upstreamable.** It works around compositor behaviour; a conformant compositor never sends the toplevel a touch inside a popup.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- Synthetic events with `send_event = TRUE`; multi-touch while a popup is open is reduced to one sequence.
- Returning FALSE from popups' `OnTouchEvent` changes touch handling on every Wayland compositor (regression risk near bug 1508608).
- The live tree gates this behind a pref (`evidence/live-snapshot.diff`).

## Testing done / not done

Compiles (cross build). Verified on device with real touch injection (see Reproduction); fix off/on compared.

## Tests upstream would want

No way to inject Wayland touch into a popup in CI. Manual plan: tap hamburger menu, tap an item, tap outside, long-press context menu then tap an item.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1508608](https://bugzilla.mozilla.org/show_bug.cgi?id=1508608) | [Wayland][touch] Addon popups and context menus do not close when clicked away using touch controls | RESOLVED FIXED in 91 | same area, different symptom |
| [1837626](https://bugzilla.mozilla.org/show_bug.cgi?id=1837626) | The Linux ARM64 wayland touch menu compatibility is kind of dire and degrading very fast | UNCONFIRMED, S3 | PinePhone/Phosh report of touch+menu bugs |
| [1615383](https://bugzilla.mozilla.org/show_bug.cgi?id=1615383) | [wayland] Popups opened via touch are wrongly positioned and uncloseable | RESOLVED DUPLICATE of 1508608 | same family |
| [1664947](https://bugzilla.mozilla.org/show_bug.cgi?id=1664947) | [Wayland] Multiple popups overlaying each other with touchscreen | RESOLVED WORKSFORME | same family |
| [1633989](https://bugzilla.mozilla.org/show_bug.cgi?id=1633989) | [Wayland] Popup issues tracker | NEW | tracker to block |

## Reproduction of related bugs

Verified 2026-12-12 (second pass, 11:30-11:50 CET) on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick, screen unlocked) with the dev copy ~/ffsfos, libxul.so mtime 2026-12-12 11:11:19 (the refactored, pref-gated build: all gating prefs exist and were toggled at runtime), run visible (non-headless), Marionette on 2858. Touch input is real: `tools/tap.py` writes input_event structs to the touchscreen evdev node (/dev/input/event5, group input, writable by defaultuser) and lipstick delivers them as wl_touch to the app (physical y = surface y + 67 for the lipstick status strip).

### Bug 1508608
- Steps: Wayland touch session: open an add-on popup or context menu by touch, then touch outside.
- Observed: Not run (no touch Wayland desktop here; fixed upstream in 91). Different symptom from ours (taps never reach the popup).
- Verdict: **different bug**
- Evidence: bug text; TODO.md

### Bug 1837626
- Steps: PinePhone + Phosh, Firefox 102 ESR: open menus by touch; the wrong entry is often triggered.
- Observed: Not run (no Phosh device). Possibly the same class, different compositor.
- Verdict: **cannot reproduce here**
- Evidence: -

### Our own failure
- Steps: exp0405v-popup-touch.py: visible dev copy, PanelUI.show(), real touch (evdev injection) on the 'New Tab' item of the app menu (popup rect 6.6,35.3 347.9x575.4 CSS), widget.wayland.redirect-touch-to-popup false/true, repeated twice.
- Observed: Every wl_touch.down is delivered to the toplevel surface (wl_surface#27), never to an xdg_popup surface, whatever the pref. redirect=false: tabs 1->1, app menu stays open, item not activated (x2). redirect=true: tabs 1->2, app menu closed, item activated (x2).
- Verdict: **reproduced on device, fixed by the redirect pref**
- Evidence: evidence/visible-popup-touch-2026-12-12.log

## Suggested reviewers

Primary `r?stransky`; alternates `r?emilio`, `r?#gtk-reviewers` (Herald adds it). Original popup-touch work in bug 1508608 was by the GTK maintainers.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::Widget: Gtk**.

## Verification 2026-12-12

Verdict: **verified on device**: with `widget.wayland.redirect-touch-to-popup` false a tap on an app-menu item does nothing (tabs 1->1, menu open); with true it activates the item (tabs 1->2, menu closed), 2/2 each. Lipstick sends all touches to the parent surface. The pref is needed on lipstick. Bug 1508608 steps (touch outside a popup) were not run.

## Blocks

Blocks: 1579348, 635134, 1633989, 1579392 (1579348 Linux-phones tracker; 635134 Wayland port; 1633989 Wayland popup tracker; 1579392 mobile-touch tracker, which is RESOLVED INACTIVE: reopen or skip it at filing time). `enter_bug_url` carries `blocked=`.

Open dependents of those trackers checked 2026-12-12 for existing matches: 2048560 / 2021245 / 2012468 (open Wayland xdg-popup rework) and 1820138; none matches 'taps on an open popup reach the toplevel', so file new and cite 1837626.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
