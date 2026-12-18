# GTK/Wayland: complete the fullscreen transition when the compositor never reports it

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component widget/gtk/nsWindow.cpp`)
- **Summary (bug title):** [Wayland] Firefox waits forever for fullscreen when the compositor ignores xdg_toplevel.set_fullscreen
- **Type / severity guess:** defect / S3
- **Status:** commented on bug 1727815 (2026-12-15); stransky agreed to a bounded fallback; submitted for review as D353166 (r=#gtk-reviewers, 1 s timeout, Gecko-state based, now behind pref widget.wayland.emulate-refused-fullscreen (default off, per stransky; set true in rpm/sfos.js); differs from patch.diff)  (readiness: medium)
- **Depends on:** none
- **Filing advice:** Do NOT file new. Comment on bug 1727815 (NEW, good-first-bug) with the approach and offer the patch; the bug's latest direction is `nsWindow::IsFullscreenSupported()`.
- **Files:** `widget/gtk/nsWindow.cpp`, `widget/gtk/nsWindow.h`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)
`evidence/live-snapshot.diff` is the newer, pref-gated form of the same code from the live tree (including the new untracked file).


## Description

**Problem.** lipstick accepts `xdg_toplevel.set_fullscreen` but never reports the `fullscreen` state back (bug 1727815 describes the
same mechanism for compositors that refuse it). `nsWindow::MakeFullScreen()` then leaves the Gecko window in a transitional state: the
fullscreen request from content (`requestFullscreen()`, video fullscreen button) never completes.

**Fix (as shipped in the fork).** After `MakeFullScreen()` on Wayland, schedule a 300 ms delayed runnable (`nsWindow::EmulateFullscreenState`).
If GDK still has no `GDK_WINDOW_STATE_FULLSCREEN` and Gecko's size mode does not match the request, synthesise the window-state change
`OnWindowStateEvent` would have received. This is the timeout approach suggested early in 1727815 (the landed variant was backed out, assertion in `nsGlobalWindowOuter.cpp`).

**Alternative upstream route.** 1727815 comment 20: compositors that cannot fullscreen should say so and `nsWindow::IsFullscreenSupported()` should
return false. Check whether lipstick (xdg_wm_base v6) sends `xdg_toplevel.wm_capabilities` without `fullscreen`: if so that is the cleaner fix.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- A synthesised state could desync GDK and Gecko if the compositor honours the request later than 300 ms (the runnable checks GDK's state first).
- Arbitrary delay; an extra runnable on every Wayland fullscreen toggle.
- Older attempt tripped an assertion: run fullscreen mochitests on a debug build.
- The live tree gates this behind a pref in `nsWindowWaylandWorkarounds.cpp` (`evidence/live-snapshot.diff`); upstream will not want a pref.

## Testing done / not done

- Fork build: fullscreen from page JS via Marionette completes (earlier sessions, no log kept). lipstick still does not enlarge the window to the panel (`evidence/notes-mobileui.md`).
- Not tested: debug build, upstream fullscreen mochitests, other compositors.

## Tests upstream would want

`dom/base/test/fullscreen`, `browser/base/content/test/fullscreen` on Linux; a refusing-compositor test would need a mock compositor.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1727815](https://bugzilla.mozilla.org/show_bug.cgi?id=1727815) | [Wayland] Firefox becomes unresponsive if the wayland compositor refuses a fullscreen request | NEW, S3, good-first-bug, unassigned | same mechanism |
| [2078254](https://bugzilla.mozilla.org/show_bug.cgi?id=2078254) | [Wayland][KDE-PIP] PiP windows cannot be moved after being double clicked | RESOLVED FIXED | cited in 1727815 as handled via IsFullscreenSupported |
| [635134](https://bugzilla.mozilla.org/show_bug.cgi?id=635134) | [meta] Firefox Wayland port | NEW | tracker |

## Reproduction of related bugs

Verified 2026-12-12 against the live tree and, where stated, on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick). Device build: dev copy ~/ffsfos on phone, libxul.so built 2026-12-12 09:39:28; older than the pref-gated live tree (has widget.wayland.constrain-popups-to-window and apz.longtap_contextmenu.enabled; the redirect-touch, keep-popups, emulate-fullscreen and dom.meta-viewport.ignore-in-internal-pages prefs are absent, i.e. those chunks run ungated and cannot be toggled off).

### Bug 1727815
- Steps: 1. Run a Wayland compositor that ignores `xdg_toplevel.set_fullscreen` (Vivarium of 2021, or sway with a refusing patch). 2. Press F11 in Firefox.
- Observed: Not run: host sway/mutter fullscreen normally, no refusing compositor available, phone unreachable. Mechanism very likely the same, unverified.
- Verdict: **cannot reproduce here**
- Evidence: evidence/notes-mobileui.md ('xdg set_fullscreen accepted but no larger configure')

## Suggested reviewers

Primary `r?stransky` (he wrote the fullscreen code and commented in bug 1727815); alternates `r?emilio`, `r?#gtk-reviewers` (Herald adds it).

Bugzilla component per `./mach file-info bugzilla-component`: **Core::Widget: Gtk**.

## Verification 2026-12-12

Verdict: **verified**.

CORRECTION: the 'alternative upstream route' (IsFullscreenSupported() via wm_capabilities, bug 1727815 comment 20) does NOT work for lipstick: it never sends wm_capabilities, and `nsWindowWaylandToplevelGtk::IsFullscreenSupported()` just returns `!IsNativePipWindow()`. Bug 1727815 comment 18 (stransky) says he cannot test because every compositor he knows allows fullscreen, so lipstick on a phone is a genuine reproducer: worth stating in the bug comment. Whole-window compositor behaviour: set_fullscreen is silently ignored, not refused with an error.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.

## Phone validation of D353166 (2026-12-17)
Series build with D353166 ported on top (downstream `widget.wayland.emulate-fullscreen` forced false), Jolla Phone, lipstick ignoring `set_fullscreen`.
Chrome `window.fullScreen = true/false`, polling `window.windowState` (1 = normal, 4 = fullscreen):
- `widget.wayland.emulate-refused-fullscreen=false`: stays normal for 3 s (request pending, compositor never answers), set_fullscreen sent once.
- `=true`: fullscreen reported at ~1.0-1.3 s after the request; leaving reports normal ~1 s after `unset`. So the 1 s timer works as designed on lipstick.
Desktop (sway) mochitests `browser-fullscreen`: no pref-related regressions; failures `from_minimize`, `newwindow`, `warning`, `content_size` (timeout) occur in both pref states; `bug1620341` and `window_open` are flaky in both.
Not covered: real touch/fullscreen video UI; the downstream series still carries its own `emulate-fullscreen` implementation (0002), not replaced yet.

### Re-verified on device 2026-12-18
Fresh `~/ffsfos-fs` run with the pref-gated build (libxul.so 2026-12-18, downstream `emulate-fullscreen` forced false), Jolla Phone, lipstick ignoring `set_fullscreen`. Same Marionette sequence (`window.fullScreen = true/false`, polling `window.windowState`):
- pref `false`: windowState stays 1 (normal) through +3.0 s after the request; `set_fullscreen` sent once, never answered.
- pref `true`: windowState 4 (fullscreen) first seen at +1.3 s, stable through +3.0 s; on leave, back to 1 at +1.3 s. `WAYLAND_DEBUG` shows one `set_fullscreen`/`unset_fullscreen`; `MOZ_LOG=Widget:5` shows `nsWindow::EmulateRefusedFullscreen: no answer to fullscreen 1` and `... 0`. Matches the 2026-12-17 results exactly.
