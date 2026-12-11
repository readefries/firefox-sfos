# GPU rendering notes (tag: gpu)

## Result
Firefox now renders with **hardware WebRender on EGL/GLES (Mali-G610 MC2, via libhybris)** instead of
"WebRender (Software)". No prefs/env needed; two in-tree fixes are required.

about:support (nsIGfxInfo / Troubleshoot) after the fixes:
- windowLayerManagerType: WebRender; numAcceleratedWindows: 1
- adapterDescription: Mali-G610 MC2, vendor ARM; webgl1/2Renderer: "ARM -- Mali-G610 MC2"
- HW_COMPOSITING, OPENGL_COMPOSITING, WEBRENDER, WEBRENDER_PARTIAL: available
- WEBRENDER_COMPOSITOR: unavailable ("Hardware Webrender requires DMAbuf support") - fine.
Before: HW_COMPOSITING blocked, WEBRENDER blocklisted FEATURE_FAILURE_GLXTEST_FAILED -> WebRender (Software).

## Root causes / in-tree changes (uncommitted)
1. `toolkit/xre/gfxtest/glxtest.cpp`: the EGL probe required `eglQueryDeviceStringEXT`
   (not exported by the Android EGL) -> "libEGL missing methods for GL test" -> GLXTEST_FAILED -> everything
   blocklisted. Made `eglQueryDeviceStringEXT`/`eglQueryDisplayAttribEXT` optional.
2. `browser/app/nsBrowserApp.cpp`: with the probe fixed, the parent crashed (SIGSEGV) in `eglInitialize` on the
   Renderer thread, inside hybris' Android linker (`/usr/lib64/libhybris/linker/q.so` +0x3a90c = its
   `__tls_get_addr`). It reads the word at TPIDR_EL0+0x10 as a dtv pointer; with glibc that is the first static
   TLS slot of the executable, which was `profiler_current_thread_id()::tid` (fault addr == thread id).
   Added a zero `thread_local` placeholder (`gHybrisTlsGuard`) so it is the first TLS slot of the `firefox`
   executable (verified with llvm-readelf: offset 0). Plain test programs didn't crash as they have no exe TLS.
   Only affects linux+aarch64.

## Diagnostics
- `gpu-test/egltest.c` (plain EGL/GLES3 wayland window; works, 60 swaps in ~40ms without vsync), `dlthread.c`,
  `segv3.c` (SEGV handler printing pc/lr/fp chain + maps).
- Device dir `~/ffsfos-gpu` (run.sh with Marionette on port 2838, `probe.py gfx.js` dumps gfx info; needs
  `MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1`). Note: a crashed run leaves `profile/lock`; remove it before the next run
  or Firefox hangs at startup with no Marionette.
- Do NOT LD_PRELOAD libEGL: breaks glxtest and RDD.

## Not verified
- No fps measurement: rAF callbacks never fired in my Marionette runs (display probably off/screen not visible to
  the compositor; mcetool unavailable). Visual correctness / stability under real use on screen is unverified.
  Rebuild/package (deploy.sh) needed to ship the fixes; no pref changes were needed (sfos.js unchanged).
- Content/RDD processes were not tested with GPU beyond WebGL reporting a Mali renderer.
