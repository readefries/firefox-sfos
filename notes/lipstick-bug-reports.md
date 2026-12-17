# Jolla bug reports (forum template), drafts

Drafts for forum.sailfishos.org, filled in from `notes/lipstick-issues.md` (which has the full evidence and source pointers).
Nothing has been posted. Fill in `UI LANGUAGE` and attach the logs named under ADDITIONAL INFORMATION before posting.

Shared values: OS VERSION 5.2.0.22 (Finlayson), HARDWARE Jolla Phone (`jp2601`, hw-release 1.0.0.26), aarch64.
All reports use the same MODIFICATIONS text, so it is given once here:

> Firefox (fork "firefox-sfos", 164.0a1, GTK3 Wayland) is installed as an RPM with its own sailjail profile `FirefoxSfos.permission`. It ships the dconf default `/desktop/lipstick-jolla-home/xdg_window_rotation=true` and a GTK input-method module `maliit-im`. No other modifications. Source: https://github.com/readefries/firefox-sfos. The reports were observed with Firefox only; a minimal Wayland client has not been tried.

---

## 1. Touch on an xdg_popup is delivered to the parent toplevel (menus cannot be tapped)

```
REPRODUCIBILITY: 100% (2 of 2 runs per setting; every wl_touch.down in the log)
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown (first time tested)

DESCRIPTION:
============
A touch inside an open xdg_popup surface is delivered to the popup's parent xdg_toplevel surface with the parent's coordinates, never to the popup surface. xdg_popup.grab is also not implemented. Clients that use xdg_popup for menus (GTK, Firefox, anything non-Qt) cannot receive taps on their menu items, and the page below the menu may get the click instead.

PRECONDITIONS:
==============
A non-Qt xdg-shell client that opens an xdg_popup (menu), e.g. Firefox with GTK3/Wayland. WAYLAND_DEBUG=1 for the proof.

STEPS TO REPRODUCE:
===================
1) Start the client and open a menu (Firefox: hamburger menu, or long-press a link for the context menu)
2) Tap an item inside the menu
3) Read the WAYLAND_DEBUG log

EXPECTED RESULT:
================
wl_touch.down/up are sent to the popup's wl_surface with popup-local coordinates (wl_touch: down is sent to the surface under the touch point). The menu item is activated.

ACTUAL RESULT:
==============
wl_touch.down/up go to the toplevel's wl_surface (wl_surface#27 in the log) with toplevel coordinates. The item is not activated and the menu stays open. The log shows 12 xdg_surface.get_popup requests and no wl_touch event for any popup surface. Real touch was injected through the touchscreen evdev node, so the normal input path was used.
With a client-side workaround that replays the touch on the popup (Firefox pref widget.wayland.redirect-touch-to-popup), tabs go 1 to 2 and the menu closes; without it 1 to 1 (2 of 2 runs each).

Source pointers: src/compositor/xdgshell/xdgpopup.cpp has no xdg_popup_grab override (generated no-op, serial never checked). Popups become child items of the parent window item (LipstickCompositor::surfaceMapped); why the popup item does not get the touch was not found in source.

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: ext/04-wayland-popup-touch-redirect/evidence/visible-popup-touch-2026-12-12.log and the "Analysis 2026-12-16" section of ext/04-wayland-popup-touch-redirect/README.md.
Suggested fix: hit-test popup surfaces first for touch like for pointer, implement xdg_popup.grab, send popup_done when touching outside.
```

---

## 2. wl_data_source.cancelled is sent when set_selection is repeated with the same source and serial (clipboard broken for GTK3 apps)

```
REPRODUCIBILITY: 100%
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
GTK3 (gtk_clipboard_set_can_store) makes GDK send wl_data_source.offer(SAVE_TARGETS) and then a second wl_data_device.set_selection with the same source and the same serial. The compositor answers with wl_data_source.cancelled. The offer that remains has no live source behind it, so every paste gets nothing. Copy/paste is unusable for such apps, and apps in other processes also receive no data.

PRECONDITIONS:
==============
Any GTK3 Wayland app that calls gtk_clipboard_set_can_store (Firefox does). WAYLAND_DEBUG=1.

STEPS TO REPRODUCE:
===================
1) Start Firefox (or another GTK3 Wayland app) with WAYLAND_DEBUG=1
2) Select text and copy it
3) Paste in the same app, or in a second instance

EXPECTED RESULT:
================
A set_selection naming the already current source is a no-op; the selection stays valid. wl_data_source.cancelled is only sent when the source is replaced by another.

ACTUAL RESULT:
==============
Two set_selection requests (same source, same serial) followed by wl_data_source.cancelled. Reading the clipboard fails (NS_ERROR_FAILURE in the same instance); a second instance never receives wl_data_device.selection. With gtk_clipboard_set_can_store turned into a no-op (LD_PRELOAD or Firefox pref widget.wayland.clipboard.can-store=false) there is one set_selection, no cancelled, and copy/paste works between two instances. On sway the double set_selection also happens, but sway does not cancel, so it is compositor specific.

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: WAYLAND_DEBUG excerpt (the two set_selection lines and the cancelled event), notes/clipboard.md.
Not verified: pasting between Firefox and Qt apps, images/HTML.
The data device code probably lives in the QtWayland fork rather than in lipstick.
```

---

## 3. Input goes only to the newest wl_keyboard/wl_pointer/wl_touch resource of a client

```
REPRODUCIBILITY: 100% (earlier device evidence; not re-run for this report)
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
When one client creates two wl_keyboard (or wl_pointer/wl_touch) objects on the same seat, the compositor delivers enter/leave/key/touch events only to the newest resource. The wl_seat protocol allows multiple objects per client, and every live resource should receive the events. Libraries that bind the seat independently (GTK plus the application) therefore lose focus or touch silently.

PRECONDITIONS:
==============
A client with two keyboard objects, e.g. Firefox before our workaround: GDK creates the first, Gecko's own wl_seat binding creates the second.

STEPS TO REPRODUCE:
===================
1) Create a second wl_keyboard (or wl_touch) on the same seat from the same client
2) Focus the window with WAYLAND_DEBUG=1

EXPECTED RESULT:
================
wl_keyboard.enter on all keyboard resources of the client (same for touch/pointer).

ACTUAL RESULT:
==============
enter only on the newest resource (#28); none on the first (#15). GDK never saw focus, so the IME failed ("the caller isn't focused window") and touch events never reached the first resource. After we stopped creating the second devices, wl_keyboard#15.enter, GDK_FOCUS_CHANGE(in) and hundreds of wl_touch#16.down/up arrived.
wl_data_device probably has the same single-resource behaviour (not hit, not tested).

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: notes/focus-touch.md, ext/15-wayland-seat-single-device-resource/. The original device logs were not kept, so please re-test with a minimal client if you need a fresh log.
```

---

## 4. xdg_toplevel is configured 86 px smaller than the panel and set_fullscreen / set_maximized are ignored (no wm_capabilities)

```
REPRODUCIBILITY: 100%
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
(a) The first xdg_toplevel.configure is 1032x2272 (the panel), then it becomes 1032x2186. In landscape it is 2186x1032 instead of 2272x1032. With the on-screen keyboard open the height is 1370.
(b) xdg_toplevel.set_fullscreen, unset_fullscreen, set_maximized and unset_maximized are accepted and do nothing: no new configure, never a fullscreen state. xdg_wm_base is v6 but xdg_toplevel.wm_capabilities is never sent, so a client cannot know that fullscreen is not supported. The state array only ever has maximized (and activated).

PRECONDITIONS:
==============
Any xdg-shell client. For (b) a client that requests fullscreen, e.g. Firefox video fullscreen button or document.documentElement.requestFullscreen().

STEPS TO REPRODUCE:
===================
1) Start a client with WAYLAND_DEBUG=1 and log xdg_toplevel.configure
2) Call xdg_toplevel.set_fullscreen on it

EXPECTED RESULT:
================
(a) A maximized window gets the work area the compositor wants clients to use, with the size advertised or documented.
(b) A configure with the fullscreen state, or wm_capabilities without the fullscreen capability so the client can fail the request cleanly.

ACTUAL RESULT:
==============
(a) 86 px stay unused (3.8% of the panel). The reason is unknown; xdgtoplevel.cpp uses the compositor size, so the reservation probably comes from the QML window wrapper.
(b) Nothing comes back. Firefox waits for the fullscreen state, so requestFullscreen() and video fullscreen never complete. Source (src/compositor/xdgshell/xdgtoplevel.cpp): XdgToplevel::sendConfigure always sends MAXIMIZED (+ACTIVATED); only set_parent, set_title, set_app_id, set_minimized, destroy are implemented.

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: ext/03-wayland-fullscreen-refused/evidence/device-fullscreen-2026-12-12.log (configure lines 224-318, set_fullscreen at 812 and 867).
Workaround on our side: Firefox emulates the fullscreen state after 1 s (Mozilla D353166 for bug 1727815), but the window still does not fill the panel.
Suggested fix: implement fullscreen (hide the cutout/status area, send the fullscreen state and full size) or send wm_capabilities without fullscreen.
```

---

## 5. Window rotation only reaches xdg-shell clients when a private dconf key is set

```
REPRODUCIBILITY: 100%
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
xdg-shell windows are only rotated by lipstick, with a swapped xdg_toplevel.configure, when dconf /desktop/lipstick-jolla-home/xdg_window_rotation is true. It is false by default and cannot be set from a sandboxed app, so non-Qt apps stay portrait. qt_extended_surface.set_content_orientation is for the legacy window wrapper and corrupts lipstick's clientOrientation when sent for an xdg surface. The only other hint, wl_output.geometry transform, is dropped by GDK, so our keyboard module binds its own wl_output.

PRECONDITIONS:
==============
Any xdg-shell client without Qt; rotate the device.

STEPS TO REPRODUCE:
===================
1) Start a GTK3/Wayland app
2) Rotate the device to landscape (or set the orientation lock)

EXPECTED RESULT:
================
The window is rotated (swapped configure) or the client is told the orientation in a protocol-visible way.

ACTUAL RESULT:
==============
No rotation with the default setting. With xdg_window_rotation=true the window rotates (verified with the orientation lock; accelerometer rotation and inverted portrait not tested). In landscape 86 px are reserved (see report 4).

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: notes/rotation.md. Suggested fix: enable xdg_window_rotation by default or add a per-app opt-in, and document it.
Note: the dconf key is global, so our RPM changes the behaviour of every xdg window on the device.
```

---

## 6. raiseProcessWindow only works for callers in the privileged group; no xdg_activation_v1

```
REPRODUCIBILITY: 100%
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
An app cannot bring its own window to the front when it is launched a second time (for example a link opened from another app). The compositor D-Bus call raiseProcessWindow is rejected for callers outside the privileged group (including sandboxed apps), and the compositor offers no xdg_activation_v1 global as an alternative.

PRECONDITIONS:
==============
Firefox running in the background; open a link from another app.

STEPS TO REPRODUCE:
===================
1) Open a link in another app so that Firefox is launched again and hands the URL to the running instance
2) Watch the card

EXPECTED RESULT:
================
The running Firefox window comes to the front (xdg_activation_v1 token or permission to raise own windows).

ACTUAL RESULT:
==============
The window stays behind and the launch card keeps a spinner. The call only succeeds from a process in the privileged group; our workaround is a setgid-privileged helper started by a system D-Bus service. Gecko's focus transfer request fails because xdg_activation_v1 is missing. (The group check itself was not found in the lipstick source; this is device behaviour.)

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: notes/single-window.md. Suggested fix: implement xdg_activation_v1, and let an app raise its own windows.
```

---

## 7. App cover for xdg-shell apps: undocumented protocol, interface-less trigger call, subsurface ignored

```
REPRODUCIBILITY: 100%
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
Non-Silica apps get a black or white card. Firefox renders into a wl_subcompositor subsurface, which lipstick ignores in the snapshot. Covers require a second toplevel tagged through private qt_extended_surface properties (WINID, CATEGORY=cover, SAILFISH_COVER_WINDOW, SAILFISH_HAVE_COVER, _APP_COVER_ACTION), which we only learned by proxying the Wayland traffic of real Silica apps. The cover action trigger(i) is called on the app's bus name without an interface name, which GDBus does not dispatch to a registered object.

PRECONDITIONS:
==============
A GTK3/xdg-shell app with a cover implementation (Firefox fork).

STEPS TO REPRODUCE:
===================
1) Start the app and switch to the app grid
2) Look at the card

EXPECTED RESULT:
================
A documented way to give an xdg-shell app a cover, or the snapshot composing subsurfaces.

ACTUAL RESULT:
==============
Black card (subsurface ignored). The tagging must happen before the first commit; GTK destroys and re-creates the wl_surface on hide/show, which loses the qt_extended_surface and with it the cover and the action. Only 5.0 and 5.2 were tried; opaque covers only.

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: notes/app-cover.md, docs/app-cover.md.
Suggested fix: document the qt_extended_surface generic properties and the cover action contract, accept the interface-less trigger call, compose subsurfaces for snapshots, add a cover role for xdg toplevels.
```

---

## 8. No text-input protocol, and the keyboard's replacement offsets lag the client by one edit

```
REPRODUCIBILITY: 100% for the missing protocol; reproducible on demand for the duplication (rate not measured)
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
The compositor offers no zwp_text_input (v3/v2) global, so non-Qt toolkits cannot use the on-screen keyboard through the standard protocol and must talk to maliit-server over its private D-Bus peer protocol (we ship a GTK input-method module). With that, the keyboard re-opens a word after Backspace with replacement offsets that are one edit behind the client text. A client that applies key events asynchronously (Firefox) then rejects the delete and the old fragment stays: typing "recieve", Backspace 3 times, "ie", tapping a suggestion gives "ReciReceive".

PRECONDITIONS:
==============
A non-Qt app using the maliit D-Bus protocol; predictive text on.

STEPS TO REPRODUCE:
===================
1) Type "recieve" in a text field
2) Tap the end of the word, press Backspace 3 times
3) Type "ie" and tap a suggestion

EXPECTED RESULT:
================
The word is replaced by the suggestion.

ACTUAL RESULT:
==============
The old fragment is kept and the suggestion is appended. Log: keyEvent(BS) then updatePreedit('Reciev', -6, 6); the client caret was at 5 and delete-surrounding(-6, 6) failed.

MODIFICATIONS: see shared text above (our module drops such stale replacements now, which hides the problem)

ADDITIONAL INFORMATION:
=======================
Attach: notes/input.md, MALIIT_IM_LOG output.
Related: the Window is shrunk to 1370 px when the keyboard shows (see report 4). Also, after a long-press context menu popup the next on-screen-keyboard characters are dropped (see report 9).
Suggested fix: provide zwp_text_input_v3 bridged to maliit-server so the keyboard tracks the real client text.
```

---

## 9. On-screen keyboard text is dropped after a context-menu popup

```
REPRODUCIBILITY: consistent in the recorded control runs (not counted)
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
After a long-press context menu (xdg_popup) has been shown and dismissed, the next characters typed on the on-screen keyboard into a page input are lost. The app menu popup and a <select> popup do not cause it. It is not a keyboard focus change (no wl_keyboard.enter/leave in any run). The cause is unknown and could be on the client side; it is reported because the same flow works for other popup types.

PRECONDITIONS:
==============
Firefox (fork) with a text input on the page.

STEPS TO REPRODUCE:
===================
1) Focus a text input and type "ab" with the on-screen keyboard
2) Long-press a link or text to open the context menu and dismiss it (tap outside)
3) Type "cd"

EXPECTED RESULT:
================
Field contains "Abcd".

ACTUAL RESULT:
==============
Field contains "Ab". Same when the menu is closed by hidePopup(). With no popup, or a <select> or app menu popup, the field has "Abcd".

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: ext/05-wayland-popup-focus-transfer/evidence/retest-2026-12-16/dbg-e2-controls.txt and run-r0..r3.log.
Suspected, untested: the input context is reset or deactivated when a popup surface is mapped and unmapped, and the D-Bus activation is not repeated.
```

---

## 10. wl_compositor and wl_seat are only version 3

```
REPRODUCIBILITY: 100%
OS VERSION: 5.2.0.22
HARDWARE: Jolla Phone (jp2601)
UI LANGUAGE: <fill in>
REGRESSION: Unknown

DESCRIPTION:
============
The compositor advertises wl_compositor v3 and wl_seat v3. Current toolkits require wl_compositor v4 (wl_surface.damage_buffer) and Firefox 164 refuses to start without a patch. Mozilla bug 1644312 about it is WONTFIX. wl_seat v3 has no wl_pointer.axis_* events from v5 and no wl_seat.release.

PRECONDITIONS:
==============
Any current GTK or Firefox build.

STEPS TO REPRODUCE:
===================
1) Run an unmodified Firefox 164 (or GTK4 app) on the device with WAYLAND_DEBUG=1

EXPECTED RESULT:
================
wl_compositor >= v4 and wl_seat >= v5 as offered by current QtWayland.

ACTUAL RESULT:
==============
Only v3; the client fails to bind. We bind v3 and use wl_surface.damage (whole surface), which costs power.

MODIFICATIONS: see shared text above

ADDITIONAL INFORMATION:
=======================
Attach: ext/14 README. Missing globals worth considering at the same time: zwp_primary_selection_device_manager_v1 (PRIMARY is app-local), xdg_toplevel_icon_v1.
```

---

## Filed 2026-12-17 (sailfishos/lipstick, GitHub issues instead of the forum)

Reports 1-9 are sailfishos/lipstick#99 to #107 in that order (popup touch #99, clipboard #100, seat resources #101, configure/fullscreen #102, rotation #103, raise/activation #104, cover #105, text-input #106, OSK after popup #107). Report 10 was added as a comment on sailfishos/lipstick#77.

## Maintainer feedback 2026-12-17

- lipstick#100 (draft 2): abranson: the Wayland spec forbids reusing a data source for another set_selection, so lipstick is right. The duplicate comes from GTK3 `can_store`; our client-side pref is the fix. Closed. The qtwayland guard is dropped.
- lipstick#102 (draft 4): the 86 px (66 cutout + 20 rounded corners) and the resize around the keyboard are intentional. Missing set_fullscreen/set_maximized handling and `wm_capabilities` are accepted as valid and stay open.
