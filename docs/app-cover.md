# Sailfish app cover (task-switcher card) for Firefox

## How lipstick covers work (verified on device with a Wayland MITM)

Silica covers are **not** loaded by lipstick from app QML. The app itself creates a
*second toplevel window* and tags it; lipstick shows that window inside the card.
Everything goes over `qt_surface_extension` (global `qt_surface_extension` v1 on lipstick):
`get_extended_surface(new_id, wl_surface)` -> `qt_extended_surface`, whose
`update_generic_property(name, array)` request carries QDataStream-serialised QVariants
(big-endian: u32 type id, u8 isNull, payload; Bool=1, ULongLong=5, Double=6, String=10 UTF-16BE).

Main window surface properties (sent by Silica `ApplicationWindow`):
- `WINID` (ulonglong, app-local counter)
- `SAILFISH_COVER_WINDOW` = string `"__winref:<cover WINID>"`
- `SAILFISH_HAVE_COVER` = true
- `_APP_COVER_ACTION` (see below)

Cover window (separate toplevel, normally sized by lipstick to 284x454 on this panel via a
`configure`): properties `WINID`, `CATEGORY` = `"cover"` (also `"silica-cover"`), `TRANSPARENT`.
Lipstick hides surfaces of that category in the normal stack and renders them in the
SwitcherItem. Cover is created lazily once the main window gets `onscreen_visibility(0)`.

Cover actions (the round `+` / `x` buttons under the card) are drawn by lipstick:
- the app owns a session-bus name `org.sailfishos.coveraction.<app>.pid<PID>.id<N>`
  with object path = same name with `/`, interface `org.sailfishos.silica.coveraction`,
  method `trigger(i id)`;
- main surface property `_APP_COVER_ACTION` = string
  `service\nmethod\nid\nimage://theme/icon-cover-new\n0` (observed for jolla-calendar;
  multi-action format unverified, presumably repeated 5-line records).
- sailjail `Base.permission` already allows owning/talking `org.sailfishos.coveraction.*`.

Currently Firefox sets none of this, so lipstick falls back to a snapshot of the window.
Desktop-file keys (`X-Nemo-*`, `X-MeeGo-*`) do not influence covers.

## Options

| # | Option | Feasible | Effort | Risk |
|---|--------|----------|--------|------|
| 1 | Native: bind `qt_surface_extension` in widget/gtk, tag a 2nd toplevel as cover, own coveraction D-Bus name | yes | medium (C++ in widget/gtk, protocol XML, GDBus, cross build) | lipstick's handling of `qt_extended_surface` on an `xdg_toplevel` (Firefox uses xdg-shell, Silica uses wl_shell) is untested |
| 2 | QML companion process | no: covers must come from the app's own Wayland client/pid; lipstick never loads external cover QML | - | - |
| 3 | Render our own bitmap (favicon grid + `+`) | yes, as the content of the cover surface in option 1: either a hidden chrome window (HTML/CSS grid of tab favicons, `CATEGORY=cover`) or an shm buffer drawn in C++ | medium-high | extra window lifecycle, memory |
| 4 | Desktop file only | doesn't give covers/actions | low | low value |

## Recommendation
Option 1 + 3: a pref-gated (e.g. in `rpm/sfos.js`, off on desktop) Sailfish-only module in
widget/gtk that
1. binds `qt_surface_extension` and sets `SAILFISH_COVER_WINDOW`/`SAILFISH_HAVE_COVER`/`WINID`
   on the main window;
2. creates a second small toplevel, `CATEGORY=cover`, whose content is a chrome page
   (favicon grid of open tabs, updated on tab events) — or a software-drawn shm buffer;
3. exports a GDBus object `org.sailfishos.coveraction.<app>.pid<PID>.id1` with `trigger(0)`
   -> opens a new tab, and sets `_APP_COVER_ACTION` with `image://theme/icon-cover-new`.

A first spike should confirm on device that lipstick accepts the cover role on xdg_toplevel;
fallback is to create the cover surface as `wl_shell_surface` (wl_shell is exposed by lipstick).

## Prototype / evidence in this repo
`tools-ft/cover/`:
- `wlproxy.py`: Wayland MITM that decodes `qt_extended_surface` properties (used with real
  Silica apps to get the ground truth above).
- `wlcover.py`: raw-protocol Python client creating a main + cover window
  (`--shell/--cover-shell wl|xdg`, `--mode plus|grid`).
- `run-on-phone.sh`: starts the client, backgrounds it by launching jolla-clock, screenshots
  the switcher via `sg privileged -c "dbus-send ... org.nemomobile.lipstick
  /org/nemomobile/lipstick/screenshot saveScreenshot string:<path>"`.

Result: lipstick accepts a non-Qt client's cover window (it sent `configure 284x454` and
`onscreen_visibility` events for it), but the switcher screenshots were inconclusive about
whether the card visibly rendered the custom cover (my test card was not located in the
switcher). Not yet tested: xdg_toplevel cover, `_APP_COVER_ACTION`, and any Firefox-side code.
No Firefox tree changes were made, so no patches were exported.

## Left to do
- Re-run the wlcover test properly (identify the card, test xdg and wl covers).
- Test `_APP_COVER_ACTION` with a real D-Bus name (needs GDBus; phone Python lacks bindings).
- Implement option 1/3 in widget/gtk behind a pref; export patches; test on dev copy.
