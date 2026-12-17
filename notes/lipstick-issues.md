# lipstick / Sailfish platform issues found while porting Firefox

Compiled 2026-12-16 from this repo's notes, `ext/*` evidence and git history. Nothing here was re-tested for this document.

- Device: Sailfish OS 5.2.0.22 (aarch64), lipstick 0.37, QtWayland compositor, 1032x2272 panel (~397 dpi).
- Globals: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_data_device_manager` v3, `wl_subcompositor`, `wl_shm`, `wl_shell`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*`, `android_wlegl`. There is no `text-input`, `primary-selection`, `xdg-activation`, `xdg-toplevel-icon` or `xdg-decoration` global.
- Client: Firefox 164.0a1, GTK 3.24.43 on Wayland (Gecko `widget/gtk`), run in sailjail.
- Lipstick source references are to `sailfishos/lipstick` (`src/compositor/...`), read on GitHub; line numbers are not given because they drift.

**Confidence**: *Confirmed* = reproduced on device with log or protocol evidence. *Source-confirmed* = read in the lipstick source and matches device behaviour. *Suspected* = inferred or not reproduced.

## Summary

| # | Title | Confidence | Severity guess | Our workaround |
|---|---|---|---|---|
| 1 | Touch on an `xdg_popup` goes to the parent toplevel; `xdg_popup.grab` ignored | Confirmed (cause in lipstick: suspected) | High (menus unusable by touch) | Redirect touches to the open popup (`ext/04`) |
| 2 | `wl_data_source.cancelled` on a repeated `set_selection` with the same source and serial | Not a lipstick bug: the spec forbids reusing a data source (abranson, lipstick#100, closed); GTK3 client behaviour | None (client-side) | `gtk_clipboard_set_can_store` disabled (pref) |
| 3 | No `primary-selection` protocol | Confirmed (global absent) | Low | PRIMARY stays app-local |
| 4 | Input goes only to the newest `wl_pointer`/`wl_keyboard`/`wl_touch` resource of a client | Confirmed | High (no focus, no touch for multi-binding clients) | Do not create second devices (`ext/15`) |
| 5 | `xdg_toplevel` height 2186 instead of the 2272 panel (86 px short) | Intentional: 66 px display cutout + 20 px rounded corners (abranson, lipstick#102) | Info | Adapt client |
| 6 | `set_fullscreen`/`set_maximized`/`unset_*` ignored, `xdg_toplevel` always configured as maximized, no `wm_capabilities` | Confirmed + source-confirmed | Medium | Emulated fullscreen state after 300 ms (`ext/03`, D353166) |
| 7 | No `xdg_activation_v1` | Confirmed (global absent) | Medium | None (a focus transfer fails harmlessly) |
| 8 | No text-input protocol (only maliit D-Bus) | Confirmed | Medium (non-Qt toolkits cannot use the keyboard natively) | Own GTK IM module `maliit-im` |
| 9 | Rotation not communicated to xdg-shell clients unless a private dconf key is set | Confirmed | Medium | Ship `xdg_window_rotation=true` as system dconf default |
| 10 | `raiseProcessWindow` rejects every caller outside the privileged group | Confirmed | Medium | setgid `privileged` helper behind a system D-Bus service |
| 11 | App cover: Gecko subsurface ignored, cover must be a second tagged toplevel, GDBus action call has no interface name | Confirmed | Medium | Own cover toplevel + `qt_surface_extension` tagging |
| 12 | No `xdg_toplevel_icon` / title-bar for xdg toplevels (card shows black or white) | Confirmed (black card), suspected (icon) | Low | Cover window (see 11) |
| 13 | After a context menu popup, OSK text is dropped in page inputs | Confirmed symptom, cause unknown | Medium | None |
| 14 | `wl_compositor` v3 only | Confirmed | Low | Fork patch: bind v3, use `wl_surface.damage` (`ext/14`) |
| 15 | Keyboard `updatePreedit`/`commitString` replacement offsets lag the client by one edit (Jolla keyboard/maliit) | Confirmed (client side fixed) | Medium | Key barrier and offset checks in `maliit-im` |
| 16 | Popup constraint adjustment works but resizes popups to the 2186 px area | Observed, not a bug | Info | none |
| 17 | libhybris `q.so` linker crashes in `__tls_get_addr` (not lipstick) | Confirmed | Medium (platform: libhybris) | `gHybrisTlsGuard` placeholder TLS slot (`ext/16`) |

---

## 1. Touch events on an `xdg_popup` are delivered to the parent toplevel; `xdg_popup.grab` is a no-op

**Symptom.** In an open Firefox menu (hamburger menu, context menu, panels), tapping an item does nothing. The tap lands on the page below the menu, and the menu stays open or the page receives a click.

**Expected.** `wl_touch.down` is sent to the surface under the touch point. For a point inside an `xdg_popup` surface that is the popup's `wl_surface`, with coordinates local to it (wl_touch: "touch down event ... surface" ; xdg-shell: popups are surfaces in their own right, and with an explicit grab the popup gets the seat's input and `popup_done` is sent when it is dismissed).

**Observed (confirmed).** With the popup open, every `wl_touch.down`/`up` is delivered to the toplevel's `wl_surface` (`wl_surface#27`) with toplevel-local coordinates, never to a popup surface. Result is the same whatever Firefox does: redirect off gives tabs 1 -> 1 with the app menu left open (2 of 2 runs); redirect on gives 1 -> 2 and the menu closes (2 of 2).
- Evidence: `ext/04-wayland-popup-touch-redirect/evidence/visible-popup-touch-2026-12-12.log`; `ext/04-.../README.md` section "Analysis 2026-12-16".
- Real touch was injected through the touchscreen evdev node, so lipstick's normal input path was used.
- In the WAYLAND_DEBUG log of that session: 12 `xdg_surface.get_popup`, 0 `xdg_popup.grab`. Gecko does not grab on Wayland and GDK 3.24 only grabs for a window mapped with a grab seat, so a missing grab is a client property. It does not explain the routing, because lipstick would not honour a grab anyway (next point).

**Source pointers (lipstick).**
- `src/compositor/xdgshell/xdgpopup.cpp` implements `destroy`, `reposition` and `popup_done` (on Close). There is no `xdg_popup_grab` override, so the generated stub is a no-op and the serial is never checked.
- Popups become child QQuick items of the parent window item with `touchEventsEnabled(true)` (`LipstickCompositor::surfaceMapped`); `LipstickCompositorWindow::handleTouchEvent` sends `wl_touch.down` for the `mouseFocus` window. We could not determine from source why the popup item does not receive the touch (Qt Quick delivery order, parent-side touch interception, or QtCompositor `Touch::sendDown` focus handling). **Suspected** cause: touch focus stays with the parent surface.
- Not run: a live trace with the screen free (log `LipstickCompositorWindow::touchEvent` on the popup item; compare with a pointer click on the popup).

**Reproduction.**
1. Run any xdg-shell client that opens an `xdg_popup` (a menu) on lipstick; Firefox 164 GTK/Wayland, or a minimal client with `xdg_surface.get_popup`.
2. Touch an item inside the popup.
3. `WAYLAND_DEBUG=1`: the `wl_touch.down` carries the toplevel surface, not the popup.

**Our workaround.** `nsWindow::RedirectTouchToPopup`: the toplevel's `OnTouchEvent` replays touches inside an open popup as pointer events on the popup (pref `widget.wayland.redirect-touch-to-popup`). See `ext/04-wayland-popup-touch-redirect/` (`patch.diff`, `evidence/live-snapshot.diff`) and `patches/firefox/`.

**Impact.** Every popup (app menu, context menu, extension panels) is unusable by touch without a client-side hack. Affects any non-Qt toolkit using xdg-shell popups. Qt clients are not affected because Qt has its own popup handling on top of its own `qt_*` extensions.

**Suggested fix.** Route `wl_touch.down` by hit test over popup surfaces first, as pointer events are; implement `xdg_popup.grab` (at least validating the serial and giving the popup seat focus) and send `popup_done` when the user touches outside.

**Severity.** High.

**Note: keyboard focus.** The related hypothesis that lipstick moves keyboard focus to a touched popup and so triggers a roll-up (`ext/05`) was **not reproduced** (zero `wl_keyboard.enter/leave` around any tap in four pref combinations). Do not report it.

---

## 2. Clipboard: `wl_data_source.cancelled` when `set_selection` repeats the current source and serial

**Symptom.** After any copy in Firefox, paste fails, in Firefox itself and in other clients.

**Expected.** `wl_data_device.set_selection(source, serial)` with the already-current source and a serial that is not older than the last one is idempotent: the selection stays, no `cancelled`. A source is cancelled only when it is replaced by another source (wl_data_source.cancelled: "the client provided the data source is no longer valid ... replaced by another selection / dnd").

**Observed (confirmed).** GTK3 `gtk_clipboard_set_can_store()` makes GDK send `wl_data_source.offer(SAVE_TARGETS)` followed by a second `wl_data_device.set_selection(same source, same serial)`. Lipstick answers with `wl_data_source.cancelled`. The offer that remains on the compositor has no live source: `receive` never delivers data, and `send` to the destroyed source is discarded.
- Without the fix: copy then read in the same instance gives `NS_ERROR_FAILURE`; a second Firefox instance sees no `wl_data_device.selection`.
- With a no-op `gtk_clipboard_set_can_store` (LD_PRELOAD): one `set_selection`, no cancel, same-instance read OK, and a second instance receives the data through `wl_data_offer.receive`.
- On sway/wlroots stock desktop Firefox sends the same double `set_selection` and sway does not cancel; copy/paste works. So this is compositor-specific.
- Evidence: `notes/clipboard.md` (repro in `~/ffsfos-clip`, `WAYLAND_DEBUG=1`, `MOZ_LOG=WidgetClipboard:5`). The raw logs are not in the repo.

**Reproduction.**
1. Any GTK3 Wayland app that calls `gtk_clipboard_set_can_store` (Firefox does in `nsClipboard::SetNativeClipboardData`). Copy text.
2. `WAYLAND_DEBUG=1`: two `set_selection` requests with the same source and serial, then `wl_data_source.cancelled`.
3. Paste in any client: nothing.

**Our workaround.** Pref `widget.wayland.clipboard.can-store`, set to false on the phone (patch in the clipboard debug worktree; `rpm/sfos.js` entry still to be added per `notes/clipboard.md`).

**Impact.** Copy/paste unusable for GTK3 apps until patched. Same pattern may affect other GTK3/GDK clients (Evolution, gedit-style apps) on Sailfish.

**Suggested fix.** In the lipstick/QtWayland `setSelection` path, ignore (no-op) a `set_selection` that names the current source, or only send `cancelled` when the source actually changes. Not checked in source: the data device code lives in Sailfish's QtWayland fork rather than in lipstick itself.

**Severity.** High.

**Not verified.** Qt-app interaction (only Firefox <-> Firefox tested), images/HTML flavours, touch-serial use for `set_selection`.

---

## 3. No primary-selection protocol

**Symptom.** Selecting text does not populate PRIMARY, so middle-click paste and cross-app PRIMARY never work.
**Expected.** `zwp_primary_selection_device_manager_v1` (or `gtk_primary_selection`) is offered by the compositor.
**Observed.** `wl_data_device_manager` v3 only; no primary-selection global (`notes/clipboard.md`). PRIMARY is app-local inside Firefox.
**Workaround.** None needed on a touch-only device.
**Impact / severity.** Low (touch phone); matters with a mouse or desktop-like use.
**Fix.** Advertise the protocol in lipstick's compositor (QtWayland has `PrimarySelection` in recent versions).
**Confidence.** Confirmed (global absent).

---

## 4. Input events go only to the most recently created device resource of a client

**Symptom.** Firefox had no keyboard focus (GDK never saw `wl_keyboard.enter`), no touch events, and the IME failed ("SetInputContext FAILED, the caller isn't focused window").

**Expected.** A client may bind `wl_seat` several times and create several `wl_pointer`/`wl_keyboard`/`wl_touch` objects; the compositor sends each event to every live resource of the client (wl_seat: "the same client may have multiple wl_pointer objects"; same for keyboard/touch). GTK and Gecko both do this independently.

**Observed (confirmed).** Gecko's `nsWaylandDisplay` binds its own `wl_seat` after GDK and creates its own devices. Lipstick delivered `wl_keyboard.enter` to Gecko's keyboard (#28), none to GDK's (#15), and touch/pointer to Gecko's no-op listeners. Without GDK focus the GtkWindow was never active.
- After avoiding Gecko's second devices: `wl_keyboard#27.release()` after the keymap, then `wl_keyboard#15.enter`, `GDK_FOCUS_CHANGE(in)`, IME calls succeed, and real taps produce `wl_touch#16.down/up` and `OnTouchEvent` hundreds of times.
- Evidence: `notes/focus-touch.md`, `ext/15-wayland-seat-single-device-resource/` (`evidence/notes-focus-touch.md`). Device logs were in `~/ffsfos-ft` and are not in the repo; the per-seat claim in `ext/15` is "earlier device evidence only, unverified today".

**Reproduction.**
1. Client binds `wl_seat` v3 twice (or creates a second `wl_keyboard` on the same seat) and uses the first one for events.
2. Focus the window. `WAYLAND_DEBUG=1`: `enter` appears only on the newest keyboard resource.

**Our workaround.** On `wl_seat` < v4: no second `wl_pointer`/`wl_touch`; fetch the keymap through a `wl_keyboard`, then `wl_keyboard.release()` it (`widget/gtk/nsWaylandDisplay.cpp`, `ext/15`, `patches/firefox/`).

**Impact.** Any client with more than one device object per seat (libraries such as GTK + a plugin, Chromium-style helpers, Qt + native code) loses input silently.

**Suggested fix.** In the QtWayland seat code, iterate over all `wl_resource`s of the client for the event (newer upstream QtWayland keeps a list of focus resources per client; the old QtCompositor in Sailfish's fork appears to keep a single one, not verified in source). Same for `wl_data_device` (see note below).

**Severity.** High. Related item: `wl_data_device` has the same single-resource behaviour; Firefox's default path avoids it (GDK alone creates the device), so this was only seen as a risk, not hit (`notes/clipboard.md`).

---

## 5. `xdg_toplevel` configured 86 px short of the panel

**Symptom.** The window is 1032x2186 instead of 1032x2272 (portrait). In landscape 2186x1032 instead of 2272x1032.

**Expected.** A maximized toplevel gets the full usable work area, or the compositor's `configure` matches the visible area clients should use (xdg_toplevel.configure: "suggests a surface change to the size").

**Observed (confirmed; reason unknown).** `xdg_toplevel#33.configure(1032, 2272, [maximized, activated])` at creation, then `configure(1032, 2186, ...)` followed by two more configures with 2186 (one state). `set_maximized` is accepted and changes nothing; the window never gets more than 2186.
- Evidence: `ext/03-wayland-fullscreen-refused/evidence/device-fullscreen-2026-12-12.log` (lines 224-318), `notes/mobileui.md` item (c), `TODO.md`, `notes/rotation.md` ("lipstick reserves ~86 px (cutout)", ~1370 px with Maliit).
- With the Maliit keyboard open the height is shrunk to 1370.

**Source pointers.** `xdgtoplevel.cpp`: `m_size` starts as the compositor size (`QSize(compositor->width(), compositor->height())`), then changes on `QWaylandSurfaceResizeOp` (from QML) or `parentPopupAreaChanged`; `xdgsurface.cpp` geometry is also used (`geometryChanged`). So the 86 px most likely comes from the QML side (a status/cutout reservation in the window wrapper) rather than from xdg-shell code. Not read in full.

**Reproduction.** Run any xdg_toplevel client full screen on a 1032x2272 device, log `xdg_toplevel.configure` with `WAYLAND_DEBUG=1`.

**Workaround.** None; the 86 px strip stays empty. Documented in `TODO.md`.

**Impact.** 3.8 % of the panel is unused and the cutout area behaviour is not predictable for apps. Also breaks fullscreen video (see 6).

**Fix.** Document the reserved area, or expose it (e.g. as `xdg_toplevel.configure_bounds`) and let clients fill the panel.

**Severity.** Medium.

---

## 6. `set_fullscreen`/`set_maximized` ignored; always maximized; no `wm_capabilities`

**Symptom.** `requestFullscreen()` and the video fullscreen button never complete in Firefox (Gecko waits for the `fullscreen` state). `window.maximize()` has no effect; `sizemode` stays `normal`.

**Expected.** Per xdg-shell: `set_fullscreen` leads to a `configure` with the `fullscreen` state (or the compositor may ignore it, but then should advertise it through `xdg_toplevel.wm_capabilities` (since v5, sent before the first configure) without the `fullscreen` capability, so clients can detect it). `unset_*` likewise. This is the premise of Mozilla bug 1727815.

**Observed (confirmed).**
- `xdg_toplevel.set_fullscreen(nil)` and `unset_fullscreen()` are accepted without error and nothing comes back: no new configure, no `fullscreen` state. `xdg_wm_base` is v6, but no `wm_capabilities` event is sent. Evidence: `ext/03-.../evidence/device-fullscreen-2026-12-12.log` (the lines at 812 and 867; widget log shows `EmulateFullscreenState` filling in).
- The configure state array is 8 bytes (two states) at first, later 4 bytes (one state), and never contains `fullscreen`. Note `xdgtoplevel.cpp` always lists `maximized` first, so the 4-byte case is probably `maximized` alone (hidden/coverized); this was not decoded.

**Source (source-confirmed, `xdgtoplevel.cpp`).**
- `XdgToplevel::sendConfigure()` always sends `XDG_TOPLEVEL_STATE_MAXIMIZED`, plus `ACTIVATED` unless hidden or coverized. It never sends `fullscreen`, `resizing`, `tiled_*`, `suspended`, and no `wm_capabilities`.
- Only `set_parent`, `set_title`, `set_app_id`, `set_minimized` and `destroy` are implemented. `set_fullscreen`, `unset_fullscreen`, `set_maximized`, `unset_maximized`, `set_min_size`, `set_max_size` are the generated no-ops. Also `show_window_menu`, `move`, `resize` are not used on a phone.

**Reproduction.** Any GTK/Wayland or SDL client: call `xdg_toplevel.set_fullscreen`, observe nothing.

**Workaround.** `nsWindow::EmulateFullscreenState`: 300 ms after `MakeFullScreen()` synthesise the state if GDK still reports none (pref-gated in our tree; patch `ext/03`; a Gecko-state-based 1 s timeout variant was submitted upstream as D353166 after comment on bug 1727815). This only completes the DOM state; the window still does not fill the panel (item 5).

**Impact.** Every fullscreen request (video, games, presentations) is broken or needs a client timeout hack. Affects every xdg-shell client, not only Firefox.

**Suggested fix.** Either implement fullscreen (hide the status bar/cutout, send `fullscreen` state and the full-panel size) or send `wm_capabilities` without `fullscreen` so well-behaved clients such as Firefox, GTK 4 and Chromium can fail the request cleanly. Also stop sending `maximized` when the window is not maximized, or accept `unset_maximized`.

**Severity.** Medium (fullscreen video is a main phone use case).

**Related.** `TODO.md`: "Fullscreen video cannot rotate (no screen orientation support)" (see 9).

---

## 7. No `xdg_activation_v1`

**Symptom.** A running Firefox cannot be brought to the front for a link, and a focus transfer from another app does nothing.

**Expected.** `xdg_activation_v1` offered, so a client can request that another surface is activated with a token from the originating input event or the launcher (`XDG_ACTIVATION_TOKEN`).
**Observed (confirmed).** No `xdg_activation_v1` global; Gecko's `TransferFocusTo` fails harmlessly (`notes/focus-touch.md`). Handing a URL to the running Firefox does not raise its window either (see 10), the launch card keeps a spinner (`notes/single-window.md`).
**Workaround.** The raise helper (item 10).
**Impact.** All GTK/Qt-less apps that expect activation. Opening a link from another app leaves the window behind.
**Suggested fix.** Implement `xdg_activation_v1` in lipstick, mapping `activate` to the existing `raiseProcessWindow`/window raise logic with permission checks on the token.
**Severity.** Medium.

---

## 8. No text-input protocol

**Symptom.** Wayland clients cannot talk to the on-screen keyboard through the standard protocol; a window must resize when the keyboard shows.

**Expected.** `zwp_text_input_v3` (or v2/`qt_text_input_method`) from the compositor with the keyboard as input method, so GTK's `wayland` IM context and Gecko's `IMContextWrapper` work unchanged.
**Observed (confirmed).** No text-input global (all `ext/*/README.md` environment lists; `notes/input.md`). The keyboard is Maliit with a private D-Bus peer protocol. Lipstick resizes the window to 1370 px when the keyboard shows (see 5).
**Workaround.** `maliit-im/im-maliit.c`, a `GtkIMContext` module speaking the maliit-server D-Bus peer protocol (activation, preedit, commit, surrounding text, orientation). Followed by the rotation fixes (9).
**Impact.** Every non-Qt toolkit needs its own maliit glue; it is fragile (see 15).
**Suggested fix.** Provide `zwp_text_input_v3` in lipstick, bridging to maliit-server.
**Severity.** Medium.

---

## 9. Window rotation: clients are not told the orientation unless a private dconf key is set

**Symptom.** Firefox stays portrait on rotation. The compositor does not tell xdg-shell clients the device orientation.

**Expected.** Either a protocol-visible orientation (e.g. `wl_output.geometry` transform, which exists but is applied only partly) or lipstick rotating all windows consistently.

**Observed (confirmed).**
- For xdg-shell windows (`XdgWindowWrapper.qml`) lipstick rotates the window item itself and sends `xdg_toplevel.configure(w, h)` with swapped dimensions (fade out/in) only if dconf `/desktop/lipstick-jolla-home/xdg_window_rotation` is true. It is off by default and not settable from a sandboxed app.
- `qt_extended_surface.set_content_orientation(mask)` is for legacy `WindowWrapper`, takes a single orientation, and on an xdg surface corrupts lipstick's `clientOrientation`, so we do not send it.
- The only angle hint is `wl_output.geometry` transform (0 portrait, 3 landscape, 2 inverted portrait, 1 inverted landscape). GDK drops that event, so `maliit-im` binds its own `wl_output` on a private queue.
- In landscape, 86 px is reserved (item 5); `screen.width/height` stay at the portrait size.
- Evidence: `notes/rotation.md`, commits `2fb95b8`, `12bd178`, `409ca9f`. Verified on device with the dconf lock; real accelerometer rotation and inverted portrait not tested.

**Workaround.** The RPM ships `xdg_window_rotation=true` as system dconf default (`rpm/90-firefox-sfos-rotation.txt`, `rpm/firefox-sfos.spec`). Note that this is a global switch changing every xdg window on the device.

**Impact.** Without it, no landscape for xdg-shell apps; and Maliit needs the angle separately.
**Suggested fix.** Enable xdg window rotation by default (it exists), or give a per-client opt-in; document it. Make `screen.width/height`-relevant state follow rotation.
**Severity.** Medium. **Confidence.** Confirmed.

---

## 10. `raiseProcessWindow` rejects callers outside the `privileged` group

**Symptom.** Starting Firefox a second time (link from another app) hands the URL to the running instance, but its window stays behind a spinner card.

**Expected.** An app (or a launcher it started) can ask to be raised, or `xdg_activation` (item 7) covers it.
**Observed (confirmed).** The lipstick D-Bus call `raiseProcessWindow` is accepted only from processes in the `privileged` group; a sandboxed Firefox, or `ssh`, is refused ("D-Bus calls needing the 'privileged' group fail from ssh", `AGENT-CONTEXT.md`). It also matches windows by `/proc/<pid>/cmdline`.
**Workaround.** `rpm/raise.c` as a setgid `privileged` binary, started by a system D-Bus service (`nl.readefries.FirefoxSfos.Raise`, `rpm/openurl.c --raise`), called by the launcher (commits `818a913`, `84732fa`; `notes/single-window.md`).
**Impact.** Every third-party app that needs to come forward on a second launch needs setgid hackery. The sailjail profile cannot grant it.
**Suggested fix.** Allow an app to raise its own windows (match caller pid or the cover action's service owner); implement `xdg_activation_v1`.
**Severity.** Medium. **Confidence.** Confirmed (behaviour); the group check itself was not re-read in source (the `raiseProcessWindow` symbol was not found by quick search of `lipstickcompositor.cpp`).

---

## 11. App cover: undocumented protocol; D-Bus action called without an interface

**Symptom.** Out of the box the Firefox card is black or white: lipstick snapshots the window, and Gecko renders into a `wl_subcompositor` subsurface which lipstick ignores.

**Expected.** A documented way for xdg-shell apps to provide a cover, or lipstick composing subsurfaces when snapshotting.

**Observed (confirmed).**
- Covers are not loaded by lipstick from app QML. The app creates a second toplevel tagged with `qt_extended_surface` properties (`WINID`, `CATEGORY=cover`, `SAILFISH_COVER_WINDOW=__winref:<id>`, `SAILFISH_HAVE_COVER`, `_APP_COVER_ACTION`; QDataStream-encoded). Learned with a Wayland MITM against real Silica apps (`docs/app-cover.md`, `tools-ft/cover/wlproxy.py`).
- lipstick calls the cover action `trigger(i)` on the app's bus name without an interface name. GDBus does not dispatch that to a registered object, so we answer it in a message filter (`notes/app-cover.md`).
- Properties must be sent before the first commit, and lipstick waits up to 5 s for the cover after `SAILFISH_HAVE_COVER`.
- The cover is drawn onto the toplevel surface itself, not into a subsurface. Bottom ~150 px stay empty for the action button.
- GTK3 destroys and re-creates the `wl_surface` on hide/show; the `qt_extended_surface` is bound to the old surface, so lipstick then sees an untagged window (no cover, no `+`). We retag on map/unmap (commit `99e4172`).
- Only the 5.0 test device and 5.2 were tried; opaque only (no ambience, `TRANSPARENT=false`).

**Workaround.** `widget/gtk/SailfishCover.cpp` + `browser/components/customizableui/PhoneCover.sys.mjs` (`notes/app-cover.md`, `patches/firefox/0007-sailfish-app-cover.patch`).

**Impact.** Any non-Silica, non-Qt app has no card at all unless it reimplements this private protocol.
**Suggested fix.** Document `qt_extended_surface` generic properties and the cover action contract; accept the interface-less `trigger` call (or send `org.sailfishos.silica.coveraction`); compose subsurfaces in the window snapshot; offer a cover role for xdg toplevels.
**Severity.** Medium (UX), no data loss.

---

## 12. No `xdg_toplevel_icon` / title information for xdg toplevels

**Symptom.** Firefox's card/launching state has no icon from the client; the app depends on the `.desktop` file.
**Expected.** `xdg_toplevel_icon_v1` or app_id lookup of the desktop file.
**Observed.** No `xdg_toplevel_icon` global; `set_app_id`/`set_title` are handled (`xdgtoplevel.cpp`). The black card without cover is reported in 11.
**Impact / severity.** Low. **Confidence.** Suspected for the icon part (not tested with a client), confirmed for the missing global.

---

## 13. Typing via the on-screen keyboard is dropped after a context-menu popup (cause unknown)

**Symptom.** After a long-press context menu on a page (also when closed with `hidePopup()`), the next characters typed on the OSK into a page input are lost. The app menu and `<select>` popups do not cause it.

**Observed (confirmed symptom).** Control runs (`exp05re-dbg-e2.py`, real touch, OSK) from `ext/05-wayland-popup-focus-transfer/evidence/retest-2026-12-16/dbg-e2-controls.txt`: type "ab", run the popup step, type "cd":

| Step | Field after "cd" |
|---|---|
| no popup | `Abcd` |
| context menu on link, tap outside | `Ab` ("cd" lost) |
| context menu on link, `hidePopup()` | `Ab` |
| context menu on text, tap outside | `Ab` |
| `<select>` open/close | `Abcd` |
| app menu open/close | `Abcd` |

No `wl_keyboard.enter/leave` occurs in any case (`run-r0..r3.log`), so it is not a keyboard focus transfer. OSK-committed text also does not open the urlbar suggestions view.

**Suspected causes (not tested).** (a) The keyboard/maliit input context is reset or deactivated when a popup surface is mapped and unmapped, and the D-Bus activation we send is not repeated; (b) lipstick resets the focus window for `qt_extended_surface`/maliit when a child surface appears. This is likely a Firefox + maliit interaction as much as a lipstick one; it is listed here because the same flow works for other popup types.

**Reproduction.** Run `ext/tools/exp05re*` or by hand: focus a text input, type with the OSK, long-press a link to open the context menu, dismiss it, type again.
**Workaround.** None. **Severity.** Medium. **Confidence.** Symptom confirmed, cause unknown; may be client-side.

---

## 14. `wl_compositor` v3 only

**Symptom.** Firefox 164 (without our patch) refuses to bind `wl_compositor` below v4 and does not start.
**Expected.** `wl_compositor` v4 (`wl_surface.damage_buffer`) as offered by every current compositor.
**Observed (confirmed).** lipstick advertises v3 (`wl.log`; `ext/14`). Mozilla bug 1644312 is WONTFIX for this reason.
**Workaround.** Bind v3 and fall back to `wl_surface.damage` (whole surface) (`widget/gtk/nsWaylandDisplay.cpp`, `WaylandSurface.cpp`; `ext/14`).
**Impact.** Whole-surface damage costs power; GTK 4 apps and Chromium may have the same issue.
**Fix.** Bump to the Wayland protocol versions of a current QtWayland (wl_compositor v4+, wl_seat v5+, `wl_data_device_manager` v3 is OK).
**Severity.** Low/Medium. **Related.** `wl_seat` is also only v3 (no `wl_pointer.axis_*` v5, `wl_seat.release` v5).

---

## 15. Jolla keyboard (maliit) replacement offsets are computed from a stale text model

**Symptom.** Predictive-text duplicates words: "Recieve", backspace 3x, "ie", tap suggestion -> "ReciReceive".
**Expected.** `updatePreedit`/`commitString` replacement offsets (`replacementStart=-6, replacementLength=6`) match the client's current text and caret.
**Observed (confirmed in log).** After `keyEvent(BS)` the keyboard re-opens the word before the caret with offsets that are one edit behind (caret at 5, `delete-surrounding(-6, 6)` fails with "aOffset is too small"). Qt apps handle keys synchronously so their model never lags; a client that applies the key asynchronously, such as Gecko (e10s), does. Evidence: `notes/input.md`, commit `99249de`.
**Workaround.** In `maliit-im/im-maliit.c`: drop the preedit/commit when the surrounding delete fails, hold server calls until Gecko's reset reaction (300 ms bound) after a synthesised key, drop "reopen" updates whose word does not match the text before the caret.
**Impact.** Text corruption in non-Qt apps. This is in maliit/the Jolla keyboard, not lipstick, but follows from item 8.
**Fix.** Make maliit track the client text through the text-input protocol, or serialise key events and surrounding text updates.
**Severity.** Medium. **Confidence.** Confirmed.

---

## 16. Observations that are not bugs (so Jolla does not need to act)

- Popup placement: lipstick honours `xdg_positioner` constraint adjustment. Popups are moved/resized inside the 2186 px area (app menu `configure(19,101,994,1644)`, context menu `set_size 855x2272` -> `configure 855x2186`). Doing this ourselves in Gecko was slightly worse (`ext/06`).
- `xdg_popup` surface input region is correct after creation (`ext/04` analysis).
- App cover resize: lipstick sizes the cover to 284x454 or 446x714 depending on the device (`docs/app-cover.md` vs `notes/app-cover.md`).

---

## 17. libhybris EGL linker crashes in `__tls_get_addr` (not lipstick)

**Symptom.** SIGSEGV in `eglInitialize` on Firefox's Renderer thread; hardware WebRender impossible.
**Cause.** `/usr/lib64/libhybris/linker/q.so` +0x3a90c (its `__tls_get_addr`) reads the word at `TPIDR_EL0+0x10` as a dtv pointer; with glibc that is the first static TLS slot of the executable. Plain test programs do not crash as they have no executable TLS.
**Workaround.** `gHybrisTlsGuard`, a zero `thread_local` placeholder (`browser/app/nsBrowserApp.cpp`; `ext/16`; `notes/gpu.md`).
**Platform component.** libhybris. Fix: make the linker's TLS emulation not assume a particular TLS layout.
**Severity.** Medium. **Confidence.** Confirmed earlier; "unverifiable today" in `ext/INDEX.md`.

---

## Items we looked at and did not find fault with lipstick

- `sailjail`: no Wayland-socket or clipboard-related denial (`notes/clipboard.md`); needed only for the DBus remote name and cover action names.
- Single-window behaviour (two cards) is Firefox's own: second launch spawned a second toplevel; fixed in Gecko (`notes/single-window.md`).
- Hardware WebRender black window and `rAF` not firing (`TODO.md`/`notes/gpu.md`) were probably display-off or libhybris, not examined further.

## Suggestions for the report

Ordered by value to third-party Wayland apps: 1 (touch to popups), 2 (data source cancel), 4 (all device resources), 6 (fullscreen/wm_capabilities), 7 (xdg_activation), 8 (text-input), 9 (rotation default), 5 (86 px), 10 (raise), 11 (covers). Test client: any xdg-shell client with a popup and a `wl_data_device` using GTK3.
