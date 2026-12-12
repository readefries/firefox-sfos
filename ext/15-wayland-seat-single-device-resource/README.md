# GTK/Wayland: do not create a second wl_pointer/wl_touch on wl_seat < v4; fetch the keymap and release

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component widget/gtk/nsWaylandDisplay.cpp`)
- **Summary (bug title):** Input never reaches GDK on compositors that deliver input only to the newest wl_pointer/wl_keyboard/wl_touch resource
- **Type / severity guess:** defect / S3
- **Status:** downstream; compositor bug workaround  (readiness: low)
- **Depends on:** none
- **Filing advice:** Do not file now.
- **Files:** `widget/gtk/nsWaylandDisplay.cpp`, `widget/gtk/nsWaylandDisplay.h`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)
`evidence/live-snapshot.diff` is the newer, pref-gated form of the same code from the live tree (including the new untracked file).


## Description

**Problem.** `nsWaylandDisplay` binds its own `wl_seat` and creates `wl_pointer`, `wl_keyboard`, `wl_touch` next to GDK's. lipstick (wl_seat v3)
sends input to the newest resource of a client, which is Firefox's with no-op listeners: `wl_keyboard.enter` never reached GDK (no focus-in, IME unusable) and touch never reached GDK.

**Fix.** For `wl_seat` < v4 skip pointer/touch and, after fetching the keymap once (needed by `KeymapWrapper`), `wl_keyboard_release()` it.

**Why probably not upstream.** Spec-compliant compositors deliver to every bound resource; this works around a compositor bug using a version heuristic.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Anything relying on Firefox's own pointer/touch listeners is disabled on seat < 4; keymap fetched once.

## Testing done / not done

On device: wl.log showed `wl_keyboard.release()`, then GDK focus-in and `OnTouchEvent` for real taps (`evidence/notes-focus-touch.md`). Content-level touch not verified.

## Tests upstream would want

n/a

## Tracker

Blocks: 1579348, 635134 (set `blocked=` in the enter_bug URL; 1579348 already depends on 635134, so the second is redundant but harmless). Checked 2026-12-12 among the dependents of 635134: **1706624** (FIXED 2021, stransky: "Don't create wl_seat but get it from Gtk", dup 1466015 "duplicate seat registration / keyboard events") is the closest match, but `origin/main` still binds its own `wl_seat` (`SetSeat`, `seat_handle_capabilities` creating pointer/keyboard/touch), and bug 1706624 comment 13 says it was only a resource-saving fix, so cite it as history and file new. Also related: 1828070 (FIXED, `RequestWaylandFocusPromise` without wl_seat), 1431049 (FIXED, crash with no keyboard). 1633989 (popup tracker) is not a match.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1633989](https://bugzilla.mozilla.org/show_bug.cgi?id=1633989) | [Wayland] Popup issues tracker | NEW | loosely related tracker |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug search: none found
- Steps: Searched Bugzilla for `wl_seat`, `libhybris`, `Sailfish`: only unrelated old bugs.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Our own failure
- Steps: Phone, WAYLAND_DEBUG=1: compare which wl_keyboard/wl_touch id receives `enter`/`down`.
- Observed: Before: Firefox's resource got events, GDK's none; after: GDK's did.
- Verdict: **reproduced earlier on device (not today)**
- Evidence: evidence/notes-focus-touch.md

## Suggested reviewers

stransky

**Verified 2026-12-12: patch applies to HEAD and `origin/main`; behaviour verified earlier on device (`evidence/notes-focus-touch.md`: `wl_keyboard.release()` after keymap, GDK gets `enter`/focus). Not re-run today. Caveat: the live tree has since refactored this into `nsWaylandDisplay` members (`SeatHasSingleDeviceResource`, `TakeKeymapFetchRequest`); `evidence/live-snapshot.diff` is that version. Hold (downstream compositor quirk).**
**Reviewers (file-info, Herald):** primary `r?#gtk-reviewers`; alternate `r?stransky`. Component: Core::Widget: Gtk.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
