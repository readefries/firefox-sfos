# Cards for private windows and extension windows

Problem: with a private window (or an extension-opened window) open, tapping the
homescreen card / app icon activates the wrong window instead of the main one.

## How lipstick treats windows (source + phone QML, read-only)

Sources: `~/git/foss/lipstick` (sailfishos/lipstick) and the phone's
`/usr/share/lipstick-jolla-home-qt5/switcher/{Switcher,SwitcherItem}.qml`
(copies in `logs/windows-cards/`). `lipstick-jolla-home` C++ (SwitcherModel) is not public.

- **One card per mapped toplevel.** Everything that is not category
  `cover`/`silica-cover`/`overlay` and not a transient child gets its own card.
  There is no grouping by app, pid or app_id. app_id (`xdg_toplevel.set_app_id`) is
  only stored as the surface class name; it is not used for matching.
- **Transient toplevels** (`xdg_toplevel.set_parent`) become children of the parent and
  get no card; raising one raises the toplevel parent.
- **Card tap** calls `windowToFront(windowId)` for exactly that window: per-window, fine.
- **Card content**: the `SAILFISH_COVER_WINDOW` = `__winref:<WINID>` property links the
  window to a cover window of the same pid with the same `WINID`
  (`LipstickCompositor::windowIdForLink`). WINID must be unique per pid per window.
  With `SAILFISH_HAVE_COVER` but no cover lipstick waits 5 s; without any cover it shows a
  snapshot (we saw black).
- **App icon tap / second launch.** Our desktop file has `X-Nemo-Single-Instance=no`, so
  lipstick launches the binary again; the launcher asks the Raise helper
  (`rpm/raise.c`) which calls `WindowModel::raiseProcessWindow(/opt/firefox-sfos/firefox)`.
  That walks `m_mappedSurfaces` (a QHash, so effectively arbitrary order), picks the
  first approved window whose `/proc/<pid>/cmdline` matches and raises it. It does not
  exclude cover windows and cannot target a window. **With more than one toplevel this
  is the most likely cause of the "wrong window" report** (inferred from source; not
  reproduced visually, see "Unverified").
- A client `qt_extended_surface.raise` goes straight to `raiseWindow` for that surface,
  with no permission check. We already use it from the cover action.

## Current behaviour on the phone (dev copy, `--name ffwc`, `WAYLAND_DEBUG=client`)

Run with `tools-ft/windows-cards-run.sh`; protocol level observations:

| Window | toplevels | qt_extended_surface | cover | title |
|---|---|---|---|---|
| main | main + `_CoverWindow` | yes (WINID, HAVE_COVER, action) | yes | "Nightly" |
| private (`OpenBrowserWindow({private:true})`) | 1, `set_parent(nil)` | none | none | "Nightly Private Browsing" |
| extension popup (`openWindow(... web-extension-popup-window)`) | 1, `set_parent(nil)` | none | none | page title |

All share the same app_id. So lipstick shows a main card with the cover, plus one
cover-less (black/snapshot) card per private/pop-out window, and the single app-wide
cover/action was bound to the first regular window only. The pop-out has no transient
parent because `windows.create` passes a null parent and `nsWindow::Create` only
sets a transient for dialogs with a parent (`nsWindow.cpp` ~4222).

## Options (ranked)

1. **One card + cover per window** (prototyped). Lipstick is per-toplevel anyway, so
   give each window a proper cover: unique WINIDs, private = neutral purple card with
   tab count and no favicons/titles (privacy), pop-out = title-only card without action
   button. Tapping a card raises exactly its window, natively in lipstick. No lipstick
   change needed. Cost: several cards, as for any multi-window Sailfish app (e.g. Browser).
2. **Raise from inside Firefox** (prototyped for the reuse path): `PhoneCover.raise(win)`
   sends `qt_extended_surface.raise` for the chosen regular window after the launcher
   forwards a URL (`PhoneLayout.openInWindow`). Fixes the icon-tap / second-launch case
   independent of `raiseProcessWindow`'s arbitrary pick. Race: the helper raises first,
   the in-app raise comes after, so ours wins. A plain icon tap with no URL still goes
   through the helper only; a full fix there needs a no-URL "raise" handler in the
   running instance (not done).
3. **Make pop-outs transient children** of the main window (no extra card). Needs an
   nsWindow fallback transient parent for parentless dialogs; behaviour of transients
   (size, touch, focus) under lipstick untested. Reasonable follow-up for extension popups
   only.
4. Status quo: one app card, other windows with black unlabeled cards.

Recommendation: 1 + 2 now; evaluate 3 for extension pop-outs afterwards.

## What is prototyped (series 0004 + 0007)

- `nsISailfishCover`: instantiated per window (`createInstance`), `init(win, withAction)`,
  new `raise()`; per-instance WINIDs and D-Bus action name `...pid<PID>.id<WINID>`;
  the instance is pinned at shutdown because D-Bus idle callbacks hold raw pointers.
- `PhoneCover.sys.mjs`: map of covers per window; kinds private/regular/popout; the
  action opens a new tab in its own window.
- `PhoneLayout.openInWindow` calls `PhoneCover.raise`.
- `patches/series.map` now maps the already present 0009 files (export was failing on them).

## Unverified

- The phone was locked with the display off for the whole session (no bypass attempted),
  so no card/tap behaviour could be observed or screenshotted; all card behaviour above
  is from protocol logs and lipstick source.
- Whether lipstick accepts several cover/WINID pairs from one pid (source says yes).
- Whether the in-app raise works for a backgrounded app.
- QHash order in `raiseProcessWindow` (inferred), SwitcherModel grouping (closed source).

## Lipstick limitations (bug-report style, not filed)

1. `WindowModel::raiseProcessWindow(binary)` picks an arbitrary matching window
   (hash order), includes cover windows, and offers no way to prefer a window
   (e.g. by app_id, last-focused or non-transient). Requested: raise the most recently
   active toplevel of the process, ignoring cover/overlay windows.
2. No `xdg_activation_v1`, so apps cannot request activation of a specific window; only
   the private `qt_extended_surface.raise` works.
3. No `xdg_toplevel_icon`; cards of xdg-shell apps cannot be given a per-window icon.
4. Cards are strictly per toplevel; no grouping by app. A documented way for xdg-shell
   apps to say "these windows belong to one card" (or to hide a toplevel from the
   switcher) would help; unclear whether `SAILFISH_APPLICATION_WINDOW` can do it.
5. The cover protocol (`qt_extended_surface` properties) is undocumented for xdg-shell apps.

## Prototype build and protocol test

The series tree built cleanly (`./mach build`, then `./mach package`) and ran on the phone
(dev copy, `WAYLAND_DEBUG=client`, locked screen). After `OpenBrowserWindow({private:true})`:
`PhoneCover._covers.size == 2`, two `_CoverWindow` toplevels, and the private window now
has its own `qt_extended_surface` with a `WINID` property (before: none at all).
`PhoneCover.raise(win)` sent `qt_extended_surface#36.raise()`. Not checked: that the two
WINID values differ (array contents are not decoded in the log), the actual card images,
and tap behaviour.

## Phone result (2026-12-17, user-tested, ~/ffsfos-fs)
Normal window + private window: two cards on the home screen, the private one in its own style. Tapping a card raises the window it belongs to (both cards). Needed `browser.window.phone-layout.cover` etc. from `rpm/sfos.js` (copied into `browser/defaults/preferences` as deploy.sh does).
Not yet tested: plain app-icon tap (raiseProcessWindow), extension `windows.create` windows, cards with the app in the background.

## Extension windows (2026-12-17, phone)
- A `windows.create({type:"popup"})` window (test extension, about:blank, title "New Tab") gets its own cover/card with its own `WINID`; seen by the user as a second card.
- The Bitwarden extension's pop-out window also gets its own card and is usable as a separate window (user-tested).
- Still untested: plain app-icon tap with several windows (lipstick `raiseProcessWindow`), cards while the app is backgrounded.
- User-tested: with the extension pop-out (Bitwarden) and a normal window open, each card raises its own window.
