// Sailfish OS phone defaults: ~397 dpi panel (1032x2272), scale 1 in the compositor.
pref("layout.css.devPixelsPerPx", "2.8");
pref("browser.uidensity", 2);
pref("dom.w3c_touch_events.enabled", 1);
pref("apz.allow_zooming", true);
pref("browser.tabs.inTitlebar", 1);
pref("widget.gtk.overlay-scrollbars.enabled", true);
pref("browser.startup.homepage", "about:home");
pref("browser.newtabpage.enabled", true);
pref("browser.window.phone-layout", true);
// Hardware WebRender initialises but presents a black window via libhybris EGL.
pref("gfx.webrender.software", true);
pref("media.webspeech.synth.enabled", false);
pref("browser.toolbars.bookmarks.visibility", "never");
pref("dom.meta-viewport.enabled", true);
// general.useragent.override (Android UA for the build's Firefox major version) is appended by deploy.sh.
// window.open() popups (e.g. FxA sign-in/SSO) would otherwise become separate toplevels (new cards under lipstick).
pref("browser.link.open_newwindow", 3);
pref("browser.link.open_newwindow.restriction", 0);
pref("widget.transparent-windows", false);
pref("browser.phone-layout.bottom-toolbar", true);
// The card in the home screen switcher shows a tab grid and a new tab button (needs lipstick).
pref("browser.window.phone-layout.cover", true);
// Scrolling down hides the bottom toolbox in landscape, where it takes too much of the height.
pref("browser.window.phone-layout.autohide", "landscape");
pref("ui.prefersReducedMotion", 1);
pref("toolkit.cosmeticAnimations.enabled", false);
// lipstick ignores xdg_positioner constraint adjustment, so layout must flip popups inside the window.
pref("widget.wayland.constrain-popups-to-window", true);
// Fat-finger hit testing (as on Android). Radii are mm converted via the screen DPI, which Wayland/lipstick may misreport, so pin it.
pref("layout.css.dpi", 397);
pref("ui.touch.radius.enabled", true);
pref("ui.touch.radius.topmm", 3);
pref("ui.touch.radius.rightmm", 3);
pref("ui.touch.radius.bottommm", 3);
pref("ui.touch.radius.leftmm", 3);
pref("ui.mouse.radius.enabled", true);
pref("ui.mouse.radius.topmm", 3);
pref("ui.mouse.radius.rightmm", 3);
pref("ui.mouse.radius.bottommm", 3);
pref("ui.mouse.radius.leftmm", 3);
pref("ui.mouse.radius.reposition", true);
// A long press on a link or image opens the context menu, restyled as a bottom sheet in the phone layout.
pref("apz.longtap_contextmenu.enabled", true);
pref("ui.click_hold_context_menus", false);
// lipstick delivers touches on an open popup to its parent surface, focuses a tapped popup, ignores xdg_toplevel.set_fullscreen.
pref("widget.wayland.redirect-touch-to-popup", true);
pref("widget.wayland.keep-popups-on-focus-transfer", true);
pref("widget.wayland.emulate-fullscreen", true);
pref("widget.wayland.clipboard.can-store", false);
pref("widget.wayland.emulate-refused-fullscreen", true);
// about:/chrome/moz-extension pages lay out at the window width.
pref("dom.meta-viewport.ignore-in-internal-pages", true);
