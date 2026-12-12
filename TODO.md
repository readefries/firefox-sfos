# TODO
- New-tab/start page overflows the 361 CSS px viewport; blank page used for now (about:blank, newtabpage disabled). Make about:home responsive and re-enable.
- Hardware WebRender shows a black window via libhybris EGL; software WebRender is the default.
- Fullscreen video cannot rotate (no screen orientation support).
- Window is capped at 2186 px by lipstick (86 px short of the panel).
- Untested: WebGL, downloads, real media under the sandbox, pinch zoom, rotation.

- App card (cover) shows an empty white box: lipstick snapshots the window. A cover is a second tagged Wayland toplevel from the app itself; see docs/app-cover.md.
- Taps are often treated as right clicks (long-press): unverified cause; needs a real-tap log (MOZ_LOG=nsWindow:5,apz.gesture:5). Touch injection via /dev/input/event5 works only while the phone is unlocked (tools-ft/tap.py).
- Popup/menu taps landing on the page below: toplevel OnTouchEvent now replays touches inside an open popup as pointer events on it (nsWindow::RedirectTouchToPopup, assumes lipstick sends them to the parent surface). Compiled but NOT verified on device (phone unreachable); check with MOZ_LOG=nsWindow:5 whether OnTouchEvent fires on the toplevel when tapping a menu.

## Phone-UI ideas borrowed from Fenix (CSS/prefs only)
- Bottom-placed toolbar (thumb reach), full-width bottom sheets for menus and extension popups.
- Make about:addons, about:preferences and other about: pages single-column at 361 px.
- Reader view and responsive about:home.

## Maintenance
- Firefox changes live in patches/firefox (BASE = commit they were made on). After editing the tree run ./export-patches.sh; on a newer Firefox run ./apply-patches.sh and fix conflicts.
- CI: .github/workflows/rebase-check.yml (weekly, hosted) and build.yml (SDK docker container, runner overridable via SFOS_RUNNER; untested on GitHub yet).
