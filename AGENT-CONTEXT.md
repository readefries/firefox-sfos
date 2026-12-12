# Shared context for Firefox-on-Sailfish agents

- Tree: /home/readefries/git/foss/firefox (read its AGENTS.md files before editing; do not commit, leave changes uncommitted).
  In-tree changes so far: widget/gtk/nsWaylandDisplay.cpp + WaylandSurface.cpp (wl_compositor v3 fallback).
- Build: `cd /home/readefries/git/foss/firefox && MOZCONFIG=/home/readefries/git/foss/firefox-sfos/mozconfig-sfos ./mach build` (cross, aarch64, GTK3 Wayland-only,
  objdir /home/readefries/git/foss/firefox-sfos/obj-sfos). ONLY ONE build/package at a time: always wrap in
  `flock /tmp/fxbuild.lock <cmd>`. Redirect output to a file under firefox/artifacts/, never pipe slow commands through head/tail.
  Other agents edit other files concurrently: keep your edits compiling, and touch only files related to your task.
- Package/deploy: firefox-sfos/deploy.sh (re-packages, bundles GTK libs + Maliit IM module into stage/, copies to ~/ffsfos/firefox on phone).
  It writes to shared paths; DON'T use it concurrently. Instead for testing: after your build, under flock run `./mach package`,
  extract the tarball (obj-sfos/dist/firefox-*.tar.xz) into your own dir, add sfoslib from sysroot like deploy.sh does, and copy to the phone as ~/ffsfos-<yourtag>/ with your own profile dir, then use a run script modelled on ~/ffsfos/run.sh.
  Final shared deploy.sh / rpm/ changes: make small, additive edits only.
- Device: `ssh sailfish.usb` (Sailfish OS 5.2.0.22, aarch64, user defaultuser, 1032x2272 panel ~397dpi, 12GB). No rsync/gdb/timeout/strings; use tar over ssh. NEVER `pkill -f` by pattern over ssh (it kills your own session) — use PIDs. The screen is shared: only one Firefox should be on screen at a time, so
  keep device test runs short and kill your processes (by PID) when done. D-Bus calls needing the 'privileged' group fail from ssh.
  You cannot see the screen and the user is not available: verify via logs, WAYLAND_DEBUG=1, MOZ_LOG, about:support dumps, Marionette/remote debugging, screenshots from Firefox itself (e.g. headless or `--screenshot`), etc.
  /tmp/libsegv-style crash backtraces: ~/ffsfos/libsegv.so (LD_PRELOAD) prints a backtrace + MOZ_CRASH reason; symbolize on the host with ~/.mozbuild/clang/bin/llvm-symbolizer against obj-sfos/dist/bin/libxul.so.
- Compositor on phone (lipstick/QtWayland): globals wl_compositor v3, wl_subcompositor, wl_shm, wl_seat v3 (pointer, keyboard, touch), wl_shell, xdg_wm_base v6, wp_viewporter, wp_fractional_scale_manager_v1, qt_* extensions, android_wlegl (hybris), no text-input protocol.
- Sysroot/toolchain: firefox-sfos/sysroot/{target,cross}; SDK container `sfos-fx` (via `distrobox-host-exec podman exec sfos-fx ...`).
- Phone prefs default file: firefox-sfos/rpm/sfos.js (ends up in defaults/pref/). Launch env: firefox-sfos/rpm/launcher.sh and ~/ffsfos/run.sh on the phone.
- Write findings/changes to firefox-sfos/notes/<yourtag>.md (what changed, what was verified, what could not be). Keep in-tree changes minimal and clean (they should be upstream-quality; add no comments unless non-trivial).
- CI patch drift: nightly-build always builds latest upstream main (`fetch-firefox.sh`) and fails on conflicts. The `rebase` workflow (`rebase-patches.sh`) refreshes patches/ + BASE in a scratch clone and opens a PR (clean) or an issue (conflicts). Never touch ../firefox for this; the scratch checkout is ../firefox-rebase.
