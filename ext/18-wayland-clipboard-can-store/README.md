# GTK/Wayland: pref to skip gtk_clipboard_set_can_store

- **Suggested Product::Component:** Core :: Widget: Gtk
- **Summary (bug title):** Wayland: pref to skip gtk_clipboard_set_can_store; compositors that cancel the re-set wl_data_source lose the copied data
- **Type / severity guess:** defect / S3
- **Status:** not yet filed  (readiness: medium)
- **Depends on:** none
- **Reviewers:** `r?#gtk-reviewers`, stransky
- **Files:** `modules/libpref/init/StaticPrefList.yaml`, `widget/gtk/nsClipboard.cpp`
- `patch.diff` is a minimal diff against BASE

## Description

**What.** `nsClipboard::SetNativeClipboardData` calls `gtk_clipboard_set_can_store()`; GTK then adds SAVE_TARGETS and GDK sends a second `wl_data_device.set_selection` for the same source. lipstick (Sailfish OS) answers with `wl_data_source.cancelled`, so the copied data can no longer be pasted, in Firefox or other clients.
**Change.** New pref `widget.wayland.clipboard.can-store` (default true, no behaviour change); when false on Wayland the call is skipped (there is no clipboard manager to save to on Wayland anyway). The fork sets it false in `rpm/sfos.js`.

## Verification

- Phone (lipstick): with the pref false, one `set_selection`, no `cancelled`, no SAVE_TARGETS; page selection copy, paste into the URL bar and a page input, and read from a second Firefox instance all work (`notes/clipboard.md`, `tests/clipboard-steps`).
- Laptop (sway): both pref values copy/read fine; widget clipboard mochitests pass.
- Not tested: Qt apps, mutter/kwin.

## Risks

Pref only; default unchanged. Alternative is a compositor-side fix.
