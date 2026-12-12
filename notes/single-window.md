# Single window

Cause of the two app cards: one Firefox process (pgrep/ps on the phone show a single /opt/firefox-sfos/firefox main process) with two
top-level windows. X-Nemo-Single-Instance=no lets lipstick start the launcher again; the second Firefox hands its (empty) command line to
the running one, and BrowserContentHandler/nsDefaultCommandLineHandler opened a new browser window for it (the same happens for
`-new-window`, `-browser`, New Window / Ctrl+N, "open in new window", tab detach). window.open/target=_blank were already tabs
(browser.link.open_newwindow=3, restriction=0 in rpm/sfos.js).

Fix (phone layout only): PhoneLayout.getReusableWindow/openInWindow; BrowserWindowTracker.openWindow, BrowserContentHandler
openBrowserWindow and URILoadingHelper.openLinkIn("window") reuse the existing non-private window (new tab or just focus);
Tabbrowser.replaceTabWithWindow is a no-op. Private windows still open (a tab cannot be private). Extension pop-out windows
(windows.create) are unchanged.

Raising: handing a URL to the running Firefox does not bring its window to the front on lipstick, and the short-lived second process
leaves a launch card with a spinner. The launcher (rpm/launcher.c) asks `nl.readefries.FirefoxSfos.Raise` (rpm/openurl.c `--raise`,
system D-Bus service file) which runs the setgid `privileged` rpm/raise.c: lipstick's `raiseProcessWindow` rejects other callers
(a sandboxed Firefox, ssh). It matches windows by `/proc/<pid>/cmdline` starting with `/opt/firefox-sfos/firefox`.
