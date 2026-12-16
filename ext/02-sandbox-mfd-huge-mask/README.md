# SandboxFilter: define MFD_HUGE_MASK/SHIFT independently of MFD_HUGETLB

- **Suggested Product::Component:** Core :: Security: Process Sandboxing (derive/confirm with `./mach file-info bugzilla-component security/sandbox/linux/SandboxFilter.cpp`)
- **Summary (bug title):** Linux build fails in SandboxFilter.cpp with old kernel headers and a new glibc: use of undeclared identifier MFD_HUGE_MASK
- **Type / severity guess:** defect / S4
- **Status:** landed upstream: bug 2104821, D352846, commit 9f010e194409 (2026-12-15); dropped from patches/firefox/0003  (readiness: high)
- **Depends on:** none
- **Filing advice:** New bug (nothing found on Bugzilla). Low priority; may be declined if only newer headers are supported, then keep downstream.
- **Files:** `security/sandbox/linux/SandboxFilter.cpp`
- `patch.diff` is a minimal diff against BASE

## Description

**Problem.** `SandboxFilter.cpp` back-fills newer kernel constants:

```
#ifndef MFD_HUGETLB
#  define MFD_HUGETLB 4U
#  define MFD_HUGE_MASK MAP_HUGE_MASK
#  define MFD_HUGE_SHIFT MAP_HUGE_SHIFT
#else
static_assert(MFD_HUGE_MASK == MAP_HUGE_MASK);
...
```

It assumes `MFD_HUGETLB`, `MFD_HUGE_MASK` and `MFD_HUGE_SHIFT` come together. glibc's `<sys/mman.h>` (`bits/mman-shared.h`, guarded by
`#ifndef MFD_CLOEXEC`) defines `MFD_HUGETLB` but not `MFD_HUGE_MASK`/`MFD_HUGE_SHIFT`; those come from `<linux/memfd.h>` of kernel headers >= 4.14.
When `<sys/mman.h>` is included first (true in the unified source `Unified_cpp_sandbox_linux2.cpp`) and the kernel headers are older,
the `#else` branch is taken and the `static_assert` fails with `use of undeclared identifier 'MFD_HUGE_MASK'`.

**Fix.** Guard each group on its own macro. No behaviour change where headers are new enough.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

None at runtime (constants only). The `static_assert`s remain when all constants exist.

## Testing done / not done

- Reduced repro compiled with the in-tree clang against the SFOS aarch64 sysroot: BASE guard fails with 3 errors, patched guard compiles (`evidence/compile.log`, `evidence/guard-repro.cpp`).
- The fork builds with `--enable-sandbox`; content sandbox level 6 is active on device (`evidence/notes-sandbox.md`).
- Not tested: desktop x86_64 (should be a no-op).

## Tests upstream would want

Build-only change; a try push is enough.

## Related bugs

None found (searched Bugzilla; see Reproduction section).

## Reproduction of related bugs

Verified 2026-12-12 against the live tree and, where stated, on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick). Device build: dev copy ~/ffsfos on phone, libxul.so built 2026-12-12 09:39:28; older than the pref-gated live tree (has widget.wayland.constrain-popups-to-window and apz.longtap_contextmenu.enabled; the redirect-touch, keep-popups, emulate-fullscreen and dom.meta-viewport.ignore-in-internal-pages prefs are absent, i.e. those chunks run ungated and cannot be toggled off).

### Bug search: none found
- Steps: Searched Bugzilla (summary substrings `MFD_HUGE_MASK`, `sandbox memfd`): no related bug.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Our own failure
- Steps: Generated Unified_cpp_sandbox_linux2.cpp with absolute paths for BASE vs patched SandboxFilter.cpp and ran `clang++ --target=aarch64-linux-gnu --sysroot=<SFOS sysroot> -fsyntax-only`.
- Observed: BASE: 4 errors `use of undeclared identifier 'MFD_HUGE_MASK'/'MFD_HUGE_SHIFT'` (lines 137, 138, 1175 x2). Patched: exit 0. Standalone SandboxFilter.cpp compiles even at BASE: the unified include order (sys/mman.h first) is required. Host headers (/usr/include/linux/memfd.h) have the macros, so desktop builds never fail.
- Verdict: **reproduced on the real unified TU; fixed by patch**
- Evidence: evidence/unified-tu-compile.log (earlier reduced repro: evidence/compile.log)

## Suggested reviewers

Primary `r?jld`; alternates `r?gcp`, `r?#sandbox-reviewers` (Herald adds `#sandbox-reviewers` as blocking anyway). Authors: Jed Davis, Tymur Boiko, serge-sans-paille.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::Security: Process Sandboxing**.

## Verification 2026-12-12

Verdict: **verified**.

Correction: the earlier verification was a reduced repro; it is now confirmed on the real unified translation unit. The failure needs sysroot glibc `bits/mman-shared.h` (defines MFD_HUGETLB) with kernel headers lacking MFD_HUGE_*.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
