# App cover (home screen card)

Pref `browser.window.phone-layout.cover` (off upstream, on in `rpm/sfos.js`, needs `browser.window.phone-layout`).
Research and protocol details: `docs/app-cover.md`.

## What it shows
The card in the lipstick switcher shows the number of open tabs, a 3x3 grid of the favicons of the tabs (the
selected tab is outlined and always included; a coloured letter tile stands in for a missing favicon) and the
standard `+` cover action, which opens a new tab and brings the window to the front.

## How it works
- `widget/gtk/SailfishCover.cpp` (`nsISailfishCover`, contract `@mozilla.org/widget/sailfishcover;1`): binds
  `qt_surface_extension` (protocol generated into `widget/gtk/wayland`), tags the main window's surface with
  `WINID`, `SAILFISH_COVER_WINDOW`, `SAILFISH_HAVE_COVER` and `_APP_COVER_ACTION`, and creates a second plain
  `GtkWindow` tagged `CATEGORY=cover`. Lipstick takes that toplevel as the card (446x714 px) while the app is in
  the background.
- The cover is drawn by GTK/cairo onto the toplevel's own surface, not by Gecko: Gecko renders into a
  subsurface, which lipstick ignores (that is also why the normal Firefox card is black).
- The action is a D-Bus name `org.sailfishos.coveraction.nl.readefries.firefox_sfos.pid<PID>.id1` (hyphen turned
  into `_`), object path derived from the name, method `trigger(i)`. Lipstick calls it without an interface
  name, which GDBus does not dispatch to a registered object, so a message filter answers it.
  The action then calls `qt_extended_surface_raise` on the main surface (this does bring the window up) and
  notifies the `sfos-cover-action` observer topic.
- `browser/components/customizableui/PhoneCover.sys.mjs` draws the picture on a canvas (favicons from
  `tab.image`), passes the RGBA pixels to `update()` (debounced on tab events) and opens the new tab on the
  `sfos-cover-action` notification. Hooked in `browser-init.js` (`init` after the tab count badge, `uninit` on unload).
- The cover is not a Gecko window, so BrowserWindowTracker, `getReusableWindow`, window enumerators and session
  restore never see it. Only the first regular, non-private window gets a cover; it is shut down on that
  window's unload and on `quit-application-granted`.

## Gotchas
- Properties must be sent before the cover's first commit; the window is realized, tagged and then shown.
- Lipstick waits up to 5 s for the cover after `SAILFISH_HAVE_COVER`, so it is created at startup with a dark placeholder.
- Leave the bottom ~150 px empty: lipstick draws the action button there.
- Generated protocol `.c`: wrap the `extern wl_surface_interface` in `#pragma GCC visibility push(default)`
  like the other protocol files, or libxul fails to link with "undefined hidden symbol".

## Not verified
Opaque cover only (`TRANSPARENT=false`; no ambience background). Only one action. Other lipstick versions than
the test device's (SFOS 5.0) are untested. The smoke tests only check the pref and the service registration
(they run headless, where no cover is created); the visual checks were done by hand on a visible dev copy.

## Card disappearing (sfos70 report)

Cause reproduced on the dev copy: GTK3 destroys a toplevel's wl_surface when
it is hidden and creates a new one when it is shown again. The
`qt_extended_surface` (WINID, SAILFISH_COVER_WINDOW, SAILFISH_HAVE_COVER,
_APP_COVER_ACTION) was bound once to the old surface, so after any hide/show of
the main window lipstick saw an untagged window: no cover, no `+`. The cover
toplevel had the same weakness.

Fix: `SailfishCover` re-tags the main surface on the shell's map/unmap and on
every `Update()`, ignores `delete-event` on the cover window and recreates it
when it gets unmapped. `Shutdown()` (run from `PhoneCover.uninit` when the main
window closes) destroys the cover, so it cannot outlive the main window; the
cover GtkWindow is not a Gecko window and does not keep the app alive.
Verified: hide/show keeps the cover and `+`; rotation and display off/on
cause no map changes.

Diagnostics: lines starting with `SailfishCover:` go to stderr
(`~/.cache/firefox-sfos.log`): create/destroy, map/unmap, retag with surface
pointers, lipstick's onscreen_visibility/property/close events, D-Bus name loss.
