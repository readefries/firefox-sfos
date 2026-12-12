# GTK/Wayland: do not roll up menus when keyboard focus moves from the toplevel to a popup

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component widget/gtk/nsWindow.cpp`)
- **Summary (bug title):** [Wayland] Touching a menu closes it before the tap arrives, because focus moves to the popup and the toplevel gets focus-out
- **Type / severity guess:** defect / S3
- **Status:** not verified on device; sibling of chunk 04  (readiness: low)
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

Compiled only; not verified on device.

## Tests upstream would want

Manual only (compositor behaviour).

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1508608](https://bugzilla.mozilla.org/show_bug.cgi?id=1508608) | [Wayland][touch] Addon popups and context menus do not close when clicked away using touch controls | RESOLVED FIXED | opposite direction |
| [1633989](https://bugzilla.mozilla.org/show_bug.cgi?id=1633989) | [Wayland] Popup issues tracker | NEW | tracker |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug 1508608
- Steps: See chunk 04.
- Observed: About closing menus; ours about closing them too early.
- Verdict: **different bug**
- Evidence: -

### Our own failure
- Steps: On the phone tap a menu item with `MOZ_LOG=nsWindow:5`; look for `OnContainerFocusOutEvent` before activation.
- Observed: Phone unreachable.
- Verdict: **unverified**
- Evidence: -

## Suggested reviewers

stransky, emilio (candidates; verify)

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
