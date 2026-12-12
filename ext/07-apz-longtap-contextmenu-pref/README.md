# APZ: pref to suppress the contextmenu event on long tap

- **Suggested Product::Component:** Core :: Panning and Zooming (derive/confirm with `./mach file-info bugzilla-component gfx/layers/apz/util/APZEventState.cpp`)
- **Summary (bug title):** Allow long tap to select text without opening a context menu (pref apz.longtap_contextmenu.enabled)
- **Type / severity guess:** enhancement / S4
- **Status:** needs design discussion; likely stays downstream  (readiness: low)
- **Depends on:** none
- **Filing advice:** Do not file yet. If filed: new enhancement bug.
- **Files:** `gfx/layers/apz/util/APZEventState.cpp`, `modules/libpref/init/StaticPrefList.yaml`
- `patch.diff` is a minimal diff against BASE

## Description

**Problem.** On Sailfish OS taps are often treated as long presses (TODO.md; cause unverified) and every long tap dispatches `contextmenu`, which opens
the desktop context menu in the middle of normal browsing.

**Fix (as shipped).** `APZEventState::FireContextmenuEvents` dispatches the synthesized `contextmenu` only when `apz.longtap_contextmenu.enabled`
(default true = no change). `eMouseLongTap` (selection) is still sent.

**Assessment.** This disables standard web-platform behaviour; upstream will want a product/spec-driven design rather than an APZ pref. Probably downstream.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Pages and UI lose the context menu on touch when disabled; bookkeeping after the skipped dispatch may need care.

## Testing done / not done

Compiles (cross). Behaviour with the pref off not verified on device.

## Tests upstream would want

`gfx/layers/apz/test/mochitest` long-tap tests with the pref flipped.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1902949](https://bugzilla.mozilla.org/show_bug.cgi?id=1902949) | Event.buttons by contextmenu is different of Chrome when using long tap | RESOLVED FIXED in 131 | same function, different concern |

## Reproduction of related bugs

Verified 2026-12-12 against the live tree and, where stated, on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick). Device build: dev copy ~/ffsfos on phone, libxul.so built 2026-12-12 09:39:28; older than the pref-gated live tree (has widget.wayland.constrain-popups-to-window and apz.longtap_contextmenu.enabled; the redirect-touch, keep-popups, emulate-fullscreen and dom.meta-viewport.ignore-in-internal-pages prefs are absent, i.e. those chunks run ungated and cannot be toggled off).

### Bug 1902949
- Steps: GeckoView or Windows tablet: long-tap an element listening for `contextmenu`, log `event.buttons`.
- Observed: Not run: Android/Windows only, fixed in 131; ours (suppressing the event) is unrelated.
- Verdict: **different bug**
- Evidence: bug 1902949

### Our own failure
- Steps: Would long-press (tap.py hold >= 600 ms) a page with apz.longtap_contextmenu.enabled true vs false and watch for `contextmenu`.
- Observed: Not run: tklock locked, no touch input. The pref exists in the dev libxul and sfos.js sets it to false; behaviour verified only by reading APZEventState::ProcessLongTap.
- Verdict: **unverified (phone locked)**
- Evidence: -

## Suggested reviewers

Primary `r?hiro` (17 of last 40 commits to APZEventState.cpp); alternates `r?botond` (owner), `r?#apz-reviewers`.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::Panning and Zooming**.

## Verification 2026-12-12

Verdict: **not verified on device**.

Unverified on device.

## Blocks

Blocks: 1579348, 1579392 (1579348 Linux-phones tracker; 635134 Wayland port; 1633989 Wayland popup tracker; 1579392 mobile-touch tracker, which is RESOLVED INACTIVE: reopen or skip it at filing time). `enter_bug_url` carries `blocked=`.

Open dependents of those trackers checked 2026-12-12 for existing matches: none found among the open dependents.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
