# glxtest: make eglQueryDeviceStringEXT / eglQueryDisplayAttribEXT optional

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component toolkit/xre/gfxtest/glxtest.cpp`)
- **Summary (bug title):** WebRender is blocked (GLXTEST_FAILED) on EGL implementations without eglQueryDeviceStringEXT
- **Type / severity guess:** defect / S3
- **Status:** approved, set to merge 2026-12-17: bug 2104811, D352779, r=stransky  (readiness: high)
- **Depends on:** none
- **Filing advice:** New bug; mention 1640053 (origin of the code) and 1751238 (same function family) as See Also.
- **Files:** `toolkit/xre/gfxtest/glxtest.cpp`
- `patch.diff` is a minimal diff against BASE

## Description

**Problem.** `get_egl_gl_status()` in `toolkit/xre/gfxtest/glxtest.cpp` bails out with
`libEGL missing methods for GL test` when `eglGetProcAddress("eglQueryDeviceStringEXT")` returns null. The function is
only needed at the very end, to find out whether the device is a software device (`EGL_MESA_device_software`) and to
read the DRM render node. EGL implementations without `EGL_EXT_device_base`/`EGL_EXT_device_query` (e.g. Android-style EGL
reached through libhybris on Sailfish OS with a Mali GPU) therefore fail the whole probe, and `GfxInfo` blocklists the hardware
features with `FEATURE_FAILURE_GLXTEST_FAILED` (WebRender falls back to software) although context creation and `glGetString` worked.

**Root cause.** The device-query entry points are in the mandatory "missing methods" check although they are only used inside one optional block.

**Fix.** Drop `eglQueryDeviceStringEXT` from the mandatory check and test both function pointers before the device block.
Behaviour on drivers that have the functions is unchanged; without them the software-device flag and render node are simply not recorded.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- Without the extension the software-device check cannot run. Mesa llvmpipe/softpipe export the extension, so the probe is not weakened for Mesa.
- No change for Mesa/NVIDIA (pointers non-null).

## Testing done / not done

- Fork device (hybris EGL, Mali-G610): with this change (plus chunk 16) `about:support` reports WebRender; before: `WEBRENDER blocklisted FEATURE_FAILURE_GLXTEST_FAILED` (`evidence/notes-gpu.md`).
- Not tested on desktop Mesa/NVIDIA.
- Not re-run on the device in this session (phone unreachable).

## Tests upstream would want

glxtest has no automated test. Manual check on desktop Linux: `about:support` Graphics section unchanged.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1640053](https://bugzilla.mozilla.org/show_bug.cgi?id=1640053) | Implement full EGL support for glxtest | RESOLVED FIXED (Core::Graphics: Layers) | origin of the code path |
| [1751238](https://bugzilla.mozilla.org/show_bug.cgi?id=1751238) | UBSan build of firefox crashing under rr (eglQueryDeviceStringEXT returning nullptr) | RESOLVED FIXED (Core::Graphics) | same function family, different trigger |

## Reproduction of related bugs

Verified 2026-12-12 against the live tree and, where stated, on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick). Device build: dev copy ~/ffsfos on phone, libxul.so built 2026-12-12 09:39:28; older than the pref-gated live tree (has widget.wayland.constrain-popups-to-window and apz.longtap_contextmenu.enabled; the redirect-touch, keep-popups, emulate-fullscreen and dom.meta-viewport.ignore-in-internal-pages prefs are absent, i.e. those chunks run ungated and cannot be toggled off).

### Bug 1640053
- Steps: Feature bug: implement EGL glxtest on Wayland. Nothing to reproduce.
- Observed: Our tree already has that work; our failure is inside it, so a different problem.
- Verdict: **not applicable**
- Evidence: toolkit/xre/gfxtest/glxtest.cpp

### Bug 1751238
- Steps: Needs a UBSan build under rr on x86_64 where the extension string is null; not available here.
- Observed: Not run. Its null-check on the extension string exists in BASE; ours is a null function pointer.
- Verdict: **different bug**
- Evidence: code reading

### Our own failure
- Steps: Cross-compiled gfxtest from BASE and from BASE+patch.diff with the obj-sfos flags, ran `gfxtest glx -w` with MOZ_GFX_DEBUG=1 on the phone (Mali-G610 via libhybris EGL).
- Observed: BASE: `libEGL missing methods for GL test`, `EGL test failed`, return 0. Patched: `get_egl_gl_status finished`, return 1, VENDOR ARM, RENDERER Mali-G610 MC2, OpenGL ES 3.2, TFP TRUE.
- Verdict: **reproduced on device, fixed by patch**
- Evidence: evidence/glxtest-base.log, evidence/glxtest-fix.log

## Suggested reviewers

Primary `r?stransky`; alternates `r?emilio`, `r?#gtk-reviewers` (add by hand: Herald adds no group for this file; module group is `#firefox-desktop-core-reviewers`). Recent authors of glxtest.cpp: stransky, rperta, heftig (reviewed by emilio).

Bugzilla component per `./mach file-info bugzilla-component`: **Core::Widget: Gtk**.

## Verification 2026-12-12

Verdict: **verified**.

Correction/addition: BASE also calls `eglQueryDisplayAttribEXT` through an unchecked pointer after the mandatory check; the patch guards both, so the null-pointer crash path is closed too. patch.diff applies as-is to the live tree.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
