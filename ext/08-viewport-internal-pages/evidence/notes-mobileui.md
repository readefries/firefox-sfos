# mobileui

## Round 3 (titlebar buttons, tab UX, FxA sign-in)
- Window buttons: `.titlebar-buttonbox-container` is `display:none` under `browser.window.phone-layout` (verified: 3 containers, display none, width 0).
- Tab UX (phone-layout): `#TabsToolbar` hidden (browser-shared.css). Default placements (CustomizableUI.sys.mjs, `phoneLayout`) put `new-tab-button` and `alltabs-button` in the nav bar instead of the tab strip; `#urlbar-container` gets `--urlbar-container-min-width: 40px` and nav-bar springs are hidden so nothing goes to overflow at 361 CSS px.
  - Verified in a headless 361px Marionette run (t3.png, tabs_a.png; script tabs_test.py): nav bar has back/fwd/reload/urlbar/new-tab/all-tabs/account/menu, overflow list empty; new-tab button added a tab (4 tabs); all-tabs panel opens, 297x306 CSS px at x=0 (fits), lists tabs with close buttons; clicking a row switched tabs (index 1 = about:preferences); close button removed a tab (4 -> 3).
  - Not verified: touch interaction, panel on the real lipstick screen, tab-count badge (none; alltabs-button has no counter).
  - CAVEAT: defaults only apply to profiles without a saved `browser.uiCustomization.state`; an existing profile keeps its old placements (tab strip buttons would be hidden with the strip). Reset the pref (about:config, restart) or Customize > Restore Defaults.
- (3) FxA sign-in: about:preferences#sync "Sign in" calls `FxAccounts.config.promiseConnectAccountURI` and loads accounts.firefox.com in the same tab (`replaceTabWithUrl`); verified: 1 window, no new process spawned, no new toplevel. So Firefox itself does not launch a second instance (no x-scheme-handler/https registration for firefox-sfos.desktop either). What can create a second toplevel is window.open() popups (FxA SSO "Continue with Google/Apple", terms): with the default `browser.link.open_newwindow.restriction=2` a `popup,width=300,height=300` window.open created a second browser.xhtml window (popup-window, 300x345) in the same process (popup_test/popup2/popup3.py). Fix shipped in rpm/sfos.js: `open_newwindow=3`, `open_newwindow.restriction=0`; verified windows stay at 1 and a tab is added.
  - The "another instance" error text is NOT reproduced; likely a second `firefox-sfos` launch (desktop file has X-Nemo-Single-Instance=no and the same profile) hitting the profile lock, e.g. from tapping the icon/app card. Need the user's exact message/log to confirm.
  - Also observed: accounts.firefox.com served a "Client Challenge" CAPTCHA page in my Marionette/Android-UA run (fxa1.png), possibly bot detection due to webdriver or the UA override; not investigated.
- Test harness: my instance uses marionette.port 2838 (port 2828 on the device is the user's Firefox!). redeploy.sh patches omni.ja files for quick CSS/JS iteration.


## Round 2 findings
- (a) Nav bar: under `browser.window.phone-layout`, `#sidebar-button`, `#unified-extensions-button`, `#vertical-spacer` are hidden (browser-shared.css). No overflow chevron; urlbar ends ~290 CSS px.
- (b) about:preferences/addons/config laid out at 980px because `dom.meta-viewport.enabled` gave tagless pages a desktop viewport. Fixed in `Document::GetViewportInfo` (dom/base/Document.cpp): about: and chrome documents ignore the desktop-viewport default on non-Android. Now they lay out at 361px and preferences' max-width rules collapse the nav (a_prefs/a_addons/a_config.png).
  - New-tab page (about:home nova grid, browser/extensions/newtab) is NOT adapted: its 3-column grid (2x148px sidebars + >=334px content) overflows (scrollWidth 679 vs 361; nt.png). Needs a newtab responsive patch (not done), or use a blank newtab.
- (c) lipstick configures 1032x2272, then 1032x2186 (~86px short, reason unknown; 1370 high with Maliit). set_maximized and xdg set_fullscreen are accepted but lipstick sends no larger configure; fullscreen does not fill the panel.
- (d) Popups: lipstick honours xdg_positioner + constraint adjustment. App menu 343px at x=18, tab context menu 196px, content context menu 299px, urlbar results in-window. All fit 361px. Identity panel/doorhangers untested.
- (e) Vertical tabs: sidebar takes ~230 CSS px leaving 118px for content, CSD buttons appear in nav bar. Not suitable; keep horizontal tabs.
- Live (non-headless) runs with the newest libxul segfault in libhybris (q.so, EGL), outside my area; popups were tested with older libxul + new omni.ja (~/ffsfos-mobileui/fo2).
- Untested: device-width viewport, pinch/double-tap zoom, touch scrolling, rotation.

## Findings
- On device the window got 500 CSS px (1428 device px) > 1032px panel: browser.xhtml `:root` min-width is 500px, so the window was wider than the screen and clipped. Fixed (below).
- Lipstick itself configures the xdg_toplevel at 1032x2186 (2272 - 86px; first configure is 1032x2272 maximized, then 2186 with only `activated`). Firefox requests set_maximized + set_window_geometry and fills what lipstick offers. window.maximize() has no visible effect (sizemode stays "normal"). Not changed; fullscreen not tried; rotation not tested.
- Titlebar: customtitlebar=true, no window controls shown.

## Changes
- browser/themes/shared/browser-shared.css: `@media -moz-pref("browser.window.phone-layout")` zeroes --window-min-width (+ vertical-tabs increase). Pref declared (false) in browser/app/profile/firefox.js.
- rpm/sfos.js: phone-layout=true, bookmarks toolbar never, dom.meta-viewport.enabled=true, mobile UA override (Firefox Android style, rv:164.0; bump with version).
- Verified on device (live window): innerWidth 361 CSS px, fits 1031px.
- Meta viewport works on GTK with the pref (`width=800` page => layout width 808, scale 0.4466 = 361/808). Not tested: device-width, pinch/double-tap zoom.

## Not done / issues
- Nav bar at 361px: urlbar overlaps extensions/overflow button (p1.png, prefs.png); about:preferences does not reflow to 361px (sidebar + cut-off content). Needs follow-up.
- xdg_popup placement, vertical tabs, touch scrolling: not tested.
- Screenshots in notes/mobileui: base.png (before), p1.png/p2.png (after), prefs.png, live2/3.png. Tools: shot.py (marionette chrome screenshot), start.sh (headless on device), patch_omni.py, vp.py. Test install ~/ffsfos-mobileui on phone (MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1, --marionette, ssh -L 2828). Headless ignores MOZ_HEADLESS_WIDTH; use window.resizeTo(361,795).
- Only `./mach build faster` was run; omni.ja in ~/ffsfos-mobileui was hand-patched, so a real package + deploy is needed.
