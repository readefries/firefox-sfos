# focus-touch findings

## Root cause (focus AND touch/pointer): Firefox's own seat devices starve GDK
lipstick (Qt compositor, wl_seat v3) sends wl_keyboard/wl_pointer/wl_touch events to only
the most recently created device resource of a client. `nsWaylandDisplay`
(seat_handle_capabilities) creates its own wl_pointer/wl_keyboard/wl_touch on a second
wl_seat binding after GDK did, so GDK's devices got nothing:
- wl_keyboard.enter went to Firefox's keyboard (#28), GDK's (#15) never saw it ->
  no GDK_FOCUS_CHANGE -> GtkWindow never focused/active -> `gFocusWindow` null,
  IMContextWrapper::mLastFocusedWindow null ("SetInputContext FAILED, the caller isn't
  focused window", SetCursorPosition/GetCurrentParagraph FAILED) -> input purpose,
  surrounding text, commits unusable.
- wl_touch/wl_pointer went to Firefox's listeners (no-ops) -> GDK never produced touch events.
(document.hasFocus() itself was true in my runs because inTitlebar=1 makes
UpdateMozWindowActive() set the active browser window on xdg "activated"; that is not
the real problem.)

## Fix (in-tree, widget/gtk/nsWaylandDisplay.cpp/.h)
For wl_seat version < 4: do not create wl_pointer/wl_touch; create wl_keyboard only to fetch
the keymap (KeymapWrapper), then wl_keyboard.release() it
(`ReleaseKeyboardKeepKeymap`). Other compositors unchanged.

## Verified on device (~/ffsfos-ft, Marionette + WAYLAND_DEBUG + MOZ_LOG)
- wl.log: `wl_keyboard#27.release()` after keymap; later `wl_keyboard#15.enter(... toplevel)`
  and GDK now emits GDK_FOCUS_CHANGE(in), GtkWindow focus-in + is-active.
- MOZ_LOG IMEHandler: OnFocusWindow called, SetInputContext succeeds, surrounding text/
  GetCurrentParagraph succeed, no FAILED after focus (one expected FAILED at startup
  before focus). document.hasFocus() true. (Maliit focus_in worked before too; now the
  Gecko side works too.)
- Touch: real taps by someone on the phone: wl_touch#16 (GDK's) .down/.up -> `OnTouchEvent`
  (nsWindow, type 37/38/39) hundreds of times. So wl_touch -> GDK -> nsWindow works.

## NOT verified
- Content-level touchstart/click/scroll/pinch (APZ): no touch happened to land on the test
  page while I watched (taps seen were toolbar-area y~55). Prefs are in place
  (dom.w3c_touch_events.enabled=1, apz.allow_zooming=true).
- `windowUtils.sendNativeTouchPoint` injection (tools-ft/touchtest.py) produced no
  OnTouchEvent under Wayland; /dev/uinput is not writable by defaultuser. Injection unresolved.
- Maliit focus_in log for the new build not re-read (only Gecko-side IME log).

## Other observations
- Fresh tree + hybris GL segfaulted at startup in libhybris linker (other agents' GPU
  changes?); worked around with gfx.webrender.software=true in my profile.
- Firefox min-width makes xdg toplevel 1429 wide vs 1032 panel (layout issue).
- lipstick has no xdg_activation -> TransferFocusTo fails (harmless).
- Beware: `mach build` without MOZCONFIG builds the host objdir.
