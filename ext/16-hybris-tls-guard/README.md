# nsBrowserApp: zero thread_local placeholder so libhybris' __tls_get_addr does not crash

- **Suggested Product::Component:** Firefox :: General (derive/confirm with `./mach file-info bugzilla-component browser/app/nsBrowserApp.cpp`)
- **Summary (bug title):** (downstream) crash in libhybris linker when the executable has static TLS at TPIDR_EL0+0x10
- **Type / severity guess:** defect / S4
- **Status:** downstream only; not for filing  (readiness: n/a)
- **Depends on:** none
- **Filing advice:** Do not file. Workaround for a libhybris linker bug; better fixed in libhybris.
- **Files:** `browser/app/nsBrowserApp.cpp`
- `patch.diff` is a minimal diff against BASE

## Description

**What.** On aarch64 glibc the first static TLS slot of the executable lives at TPIDR_EL0+0x10. libhybris' Android linker (its `__tls_get_addr`) reads that word as a
pointer and crashes when it is non-zero. Once glxtest passes (chunk 01) the parent crashes in `eglInitialize` on the renderer thread (fault address equals a thread id from the first TLS variable).
The fork declares `thread_local uintptr_t gHybrisTlsGuard = 0` in `nsBrowserApp.cpp` so it takes slot 0.

**Assessment.** Fragile (depends on TLS layout order) and a libhybris bug. Keep downstream.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Relies on being the first TLS variable; new TLS before it breaks it silently.

## Testing done / not done

Device: hardware WebRender works with the guard (`evidence/notes-gpu.md`). Not tested without.

## Tests upstream would want

n/a

## Related bugs

None found (searched Bugzilla; see Reproduction section).

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug search: none found
- Steps: Searched Bugzilla for `libhybris`: nothing relevant.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Our own failure
- Steps: Fork build with chunk 01 but without the guard, EGL init.
- Observed: SIGSEGV in the hybris linker on the Renderer thread (notes/gpu.md).
- Verdict: **reproduced earlier on device (not today)**
- Evidence: evidence/notes-gpu.md

## Suggested reviewers

n/a (never file; libhybris bug). If ever needed: `r?#firefox-desktop-core-reviewers`, Firefox::General.

**Verified 2026-12-12: patch applies to HEAD and `origin/main`; `gHybrisTlsGuard` present in `nsBrowserApp.cpp`. The aarch64 executable-TLS claim is plausible but not reproduced on device: unverifiable.**

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
