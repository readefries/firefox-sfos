# im-maliit: GTK3 input method module for Sailfish OS's Maliit keyboard

lipstick exports no `zwp_text_input` global, so GTK's Wayland IM does nothing.
`im-maliit.so` is a `GtkIMContext` (id `maliit`) that talks to `maliit-server`
directly over D-Bus with GDBus (maliit-glib is not on the device).

## Protocol (as implemented)

1. Session bus: read `org.maliit.Server.Address.address` from
   `org.maliit.server` at `/org/maliit/server/address` (a `unix:path=` address).
   Fallback: `$XDG_RUNTIME_DIR/maliit-server/dbus-socket`.
2. Open a peer connection (client auth, delayed message processing). Export
   `com.meego.inputmethod.inputcontext1` at `/com/meego/inputmethod/inputcontext`,
   then start message processing.
3. Call `com.meego.inputmethod.uiserver1` at `/com/meego/inputmethod/uiserver1`:
   `registerAttributeExtension(0,"")`, `activateContext`,
   `updateWidgetInformation(a{sv}, focusChanged)`, `showInputMethod`,
   `hideInputMethod`, `reset`.
   State keys: focusState, surroundingText, cursorPosition, anchorPosition,
   contentType, autocapitalizationEnabled, hiddenText, predictionEnabled,
   maliit-inputmethod-hints, enterKeyType, hasSelection, toolbarId
   (cursorRectangle/winId are omitted; Qt's QRect cannot be marshalled).
4. Server calls back: `commitString` -> `commit`, `updatePreedit` ->
   `preedit-changed` (single underline), `keyEvent` -> synthesized GdkEventKey
   via `gdk_event_put` (Backspace, Return, ...), replacementLength>0 ->
   `delete-surrounding`. `preeditRectangle`/`selection` reply false; other
   calls are accepted and ignored.

Behaviour: focus-in activates and shows; focus-out sends focusState=false and
hides after 150 ms unless a new focus-in arrives; `reset` commits any preedit
locally and resets the server; surrounding text comes from the
`retrieve-surrounding` signal (UTF-8 byte offsets converted to UTF-16).
`GTK_INPUT_HINT_INHIBIT_OSK` suppresses showing.

## Build / deploy

* `./build.sh` cross-builds `out/im-maliit.so`, `out/test-entry`,
  `out/mock-server` (clang + the sysroot in `../sysroot`).
* `make-cache.sh <root>` prints the immodules cache for an install root.
* `../deploy.sh` bundles the module into `sfoslib/gtk-3.0/3.0.0/immodules/`,
  with `sfoslib/immodules.cache` using `/opt/firefox-sfos` paths (RPM payload,
  the spec copies the whole tree) and a device cache using `$HOME/ffsfos`.
* `rpm/launcher.sh` and `~/ffsfos/run.sh` set `GTK_IM_MODULE=maliit`,
  `GTK_IM_MODULE_FILE=$D/sfoslib/immodules.cache`, and a session-bus fallback.

Env: `MALIIT_IM_LOG=path|-` logs; `MALIIT_IM_ADDRESS=unix:path=...` uses a
direct peer address (for the mock server).

## Verification

Verified on device:
* Real maliit-server: connection, all calls accepted, and server replied
  `updateInputMethodArea(0,1436,1032,836)` (keyboard shown).
* `mock-server` scripted session against a GtkIMMulticontext
  (`GTK_IM_MODULE=maliit`): preedit, commit, replacement via delete-surrounding,
  Backspace/Return injection, printable keyEvent, reset commits preedit.
* Firefox starts with the module loaded (contexts created, client window set).

Not verified: typing on the real keyboard UI; Firefox DOM events (in my test
Firefox's page never got focus so `focus_in` never reached the module, cause
undetermined: `document.hasFocus()` stayed false although a
`wl_keyboard.enter` was received); hide on real focus-out; keyboard re-show
after the user dismisses it with the IM's own button while the field stays
focused (GTK3 has no show request, Firefox won't re-call focus_in); keyboard
area is not propagated to Firefox, so it may overlay content.

Test tooling: `test-entry.c`, `mock-server.c`, `device-test.sh`,
`device-mock-test.sh`, `test-assets/` (real Firefox + listener).
