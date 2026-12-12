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
pref("general.useragent.override", "Mozilla/5.0 (Android 14; Mobile; rv:164.0) Gecko/164.0 Firefox/164.0");
// window.open() popups (e.g. FxA sign-in/SSO) would otherwise become separate toplevels (new cards under lipstick).
pref("browser.link.open_newwindow", 3);
pref("browser.link.open_newwindow.restriction", 0);
pref("widget.transparent-windows", false);
pref("browser.phone-layout.bottom-toolbar", true);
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
// Long-press must not fire contextmenu (accidental right clicks); it still selects text.
pref("apz.longtap_contextmenu.enabled", false);
pref("ui.click_hold_context_menus", false);
