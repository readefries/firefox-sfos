# Clipboard findings (copy/paste broken on lipstick)

## Stack
- Default path is GTK clipboard: `widget.wayland.native-data-session` is false, so `nsClipboard` uses
  `RetrievalContextGtk` and GDK's own wl_data_device (bound once, on GDK's seat). Gecko's `nsWaylandDisplay`
  only binds the data/primary-selection managers, it never creates a data device, so the
  "latest device resource wins" lipstick problem (notes/focus-touch.md) does not hit it.
- lipstick advertises wl_data_device_manager v3 only (no primary-selection protocol): PRIMARY is app-local.
- GDK uses the newest input serial (here the wl_keyboard.enter serial) for `set_selection`; lipstick accepts it.
  Touch-serial use could not be checked (no touch injection); not suspected.
- sailjail: FirefoxSfos.permission does not affect Wayland sockets; no clipboard-related denial seen.

## Root cause (reproduced, ~/ffsfos-clip, WAYLAND_DEBUG=1 + MOZ_LOG=WidgetClipboard:5)
`nsClipboard::SetNativeClipboardData` calls `gtk_clipboard_set_can_store()`. GTK then adds SAVE_TARGETS, and GDK
issues `wl_data_source.offer(SAVE_TARGETS)` + a SECOND `wl_data_device.set_selection(same source, same serial)`.
lipstick answers with `wl_data_source.cancelled()`; the compositor-owned offer that remains has no live source
(`receive` fd never gets data; `send` to the destroyed source is "discarded").
Result: after any copy (page, URL bar, context menu), paste fails in Firefox itself AND in other clients.
- Without fix: copy then read in same instance -> NS_ERROR_FAILURE; second Firefox instance sees no
  `wl_data_device.selection` at all.
- With `LD_PRELOAD` no-op `gtk_clipboard_set_can_store`: one set_selection, no cancel, same-instance read OK,
  second instance receives "hello-from-A" via `wl_data_offer.receive`.

## Fix
Commit a806603a8930 in worktree ~/git/worktrees/firefox-clip-debug (on BASE): skip `gtk_clipboard_set_can_store` on
Wayland (no CLIPBOARD_MANAGER there anyway). Verified only through the LD_PRELOAD equivalent, not rebuilt.
Upstreamable as a small Core::Widget: Gtk patch (rationale: no clipboard manager on Wayland); alternative is a
lipstick fix (don't cancel when set_selection repeats the current source).

## Not verified
Real touch long-press selection handles/context menu Copy/Paste items, interaction with Qt apps (only
Firefox<->Firefox tested), PRIMARY, images/HTML flavors. They share the same set path, so should be fixed by the same change.

## Laptop validation (sway/wlroots, desktop build of the worktree, obj in worktree)
- Only sway is available (no mutter/kwin tested). Stock desktop Firefox on sway ALSO does the double
  `set_selection` + `SAVE_TARGETS` offer, but sway does not cancel the source; copy/read works.
- Final form: pref `widget.wayland.clipboard.can-store` (default true = upstream behaviour unchanged);
  commit in ~/git/worktrees/firefox-clip-debug (amended from the unconditional skip). Phone should set it false
  (`pref("widget.wayland.clipboard.can-store", false);` is in rpm/sfos.js).
- can-store=false on sway: one set_selection, no SAVE_TARGETS, read OK.
- Mochitests (widget/tests browser_test_clipboard_contextmenu/clipboardcache/getDataIfSmallerThan_parent +
  test_clipboard*.html), both pref values: all pass; test_clipboard_cache_chrome.html has a pre-existing flake
  (1 failure seen once with true, once with false in repeated runs).
- Why a pref and not a runtime check: the cancel arrives after set_selection, so it can't be known in advance;
  reacting to `cancelled` by re-setting would race/loop. Unconditional skip on Wayland is simplest but changes
  GNOME/KDE behaviour untested; pref is the least risky for upstream and laptop.

## Phone verification of the rebuilt package (2026-12-16, ~/ffsfos-clipfix)
- Patch series: nsClipboard.cpp is `patches/firefox/0008-wayland-clipboard-can-store.patch`; the pref itself lives in
  0006 (shares StaticPrefList.yaml). `export-patches.sh --check` OK. maliit-im (99249de) is built into the package by deploy.sh.
- Build with the patch, pref false via defaults/preferences/sfos.js, WAYLAND_DEBUG=1 + MOZ_LOG=WidgetClipboard:5:
  1 `set_selection`, 0 `cancelled`, 0 SAVE_TARGETS.
- Page paragraph selected + cmd_copy: clipboard read-back, URL bar paste and page input paste all returned "page-copied-text"
  (tests/clipboard-steps/*.js via tests/clipboard-marionette.py).
- Second Firefox instance (B) received `wl_data_device.selection` and `wl_data_offer.receive` and read "page-copied-text".
- Not tested: real touch long-press UI and Qt apps (no wl-paste/Notes automation available); screen use was Marionette-only.
- Upstream chunk: ext/18-wayland-clipboard-can-store (not yet filed).

## Lipstick/qtwayland fix validation (2026-12-17) - BUILT, NOT VALIDATED ON DEVICE
- Fix: sailfishos/qtwayland `mer-5.6`, local branch `clipboard-repeat-set-selection` (fedbf75, `DataDevice::data_device_set_selection`
  ignores a set_selection naming the already current source). Compositor lib is `libQt5Compositor.so.5` (QtCompositor 5.6.3),
  shipped by rpm `qt5-qtwayland-wayland_egl` (spec `rpm/qtwayland.spec`, version 5.6.3).
- Built for aarch64 with the existing `sfos-fx` container (coderus/sailfishos-platform-sdk:5.2.0.15, target SailfishOS-5.2.0.15-aarch64):
  `git archive` into the container, `git init` + commit, `mb2 -t SailfishOS-5.2.0.15-aarch64 build` (log: logs/qtw-build.log).
  Artifacts: ~/git/worktrees/qtwayland-build/RPMS/ (+ extracted usr/lib64/libQt5Compositor.so.5.6.3). Built against 5.2.0.15, device is 5.2.0.22
  (same Qt/qtwayland 5.6.3 line; the device's exact rpm version was not checked).
- Device validation NOT done: phone unreachable (sailfish.usb 192.168.2.15, sailfish, .mobile, .work all time out / no route). No backup
  or replacement was made; phone untouched. Still to do: compare `rpm -q qt5-qtwayland-wayland_egl` on the device, back up
  /usr/lib64/libQt5Compositor.so.5.6.3, install, restart lipstick, run ~/ffsfos-clipfix with can-store=true and check no
  `wl_data_source.cancelled`, A->B paste, and copy A then copy B still cancels A.

## qtwayland PR #6 (protocol-updates) on the phone (2026-12-17) - BUILT, NOT INSTALLED
- Direction changed: clipboard guard (fedbf75) dropped (abranson: GTK3 client issue). Now validating sailfishos/qtwayland PR #6
  (wl_compositor v4, multi-resource focus; lipstick#101/#77).
- PR #6 head (6462338) is based directly on tag `sailfishos/5.6.3+git6` (f377218), which is the device version
  (qt5-qtwayland-wayland_egl 5.6.3+git6-1.11.2.jolla), so no rebase needed.
- Built for aarch64 via sfos-fx / `mb2 -t SailfishOS-5.2.0.15-aarch64 build`; artifacts and extracted lib
  (sha256 cc601e04...1588) in ~/git/worktrees/qtwayland-build-pr6/. Device original lib sha256 e0d36b4e...9288.
- Blocked: no non-interactive root on the phone (`devel-su` fails without a tty/password, no sudo, no root ssh key).
  Per the safety rules nothing was backed up, installed, or restarted; phone untouched.
- To do once someone provides root: back up /usr/lib64/libQt5Compositor.so.5.6.3, copy the built lib in, `systemctl --user restart lipstick`,
  record WAYLAND_DEBUG (wl_compositor version, wl_seat/keyboard/pointer/touch resources) before/after, restore if anything breaks.
