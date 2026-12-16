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
