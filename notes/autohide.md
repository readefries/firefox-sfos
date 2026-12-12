# Toolbox auto-hide

Pref `browser.window.phone-layout.autohide` (`never` upstream, `landscape` in `rpm/sfos.js`, or `always`),
only with `browser.window.phone-layout` and `browser.phone-layout.bottom-toolbar`. Changes apply live.

Android's dynamic toolbar (`apz.dynamic_toolbar`) needs the embedder's compositor UI, so it is not used.
The fullscreen auto-hide is tied to fullscreen state, so this is a small separate controller.

## Design

* `PhoneAutohide.sys.mjs` (`customizableui`, created from `browser-init.js`) keeps one state per window in the
  `phone-autohide` root attribute: none = toolbox in the layout (as without auto-hide); `hidden` = toolbox
  `position: fixed`, moved below the window, so the content area grows into its place, plus a 20px reveal handle
  (`#phone-autohide-handle`, a pill at the bottom edge); `peek` = the toolbox over the content, the content
  keeps its size (no relayout, so the viewport does not jump). hidden <-> peek only moves the toolbox.
* `PhoneScroll` actor (`PhoneScrollChild/Parent`, top-level documents only, `enablePreference` phone-layout):
  the child watches `scroll` and reports `down`/`up` after 24 CSS px in one direction and `top` at scrollY 0.
  Pages that scroll less than 100px never report `down`. Scrolling within 400ms after a `resize` is ignored
  (the page clamping to its new size after hide/show must not look like a swipe up).
* Down hides, up peeks, top shows. The toolbox returns to the layout on `top`, urlbar focus, page load start
  (`busy`) and tab switch. A reveal handle tap peeks. While the urlbar is focused or a popup is open it does not
  hide. A popup that opens while hidden peeks the toolbox first without animation, so the link/selection sheet
  (`PhoneLayout.openContextMenu`) and panels anchor to its real place.
* `landscape` means window width > height, re-evaluated on resize but frozen while the urlbar is focused (Maliit
  resizes the window). Fullscreen disables it. The toolbox is only moved, not `visibility: hidden`, so it can
  still be focused (a focus brings it back).
* z-index: the toolbox and handle use `--browser-area-z-index-toolbox-while-animating`; the tab box is above the
  default toolbox z-index.

## Verified on the phone (dev copy, forced landscape and portrait)

Real touch drags (tools-ft/tap.py; screen (sx,sy) -> raw x=1032-sy, y=sx in landscape): scroll down hides,
scroll up peeks, handle tap peeks, content 268 -> 360 CSS px; screenshots; urlbar focus, popups, load start, tab
switch, pref switching (`always` in portrait), rotation clearing the state. `tools-ft/autohide-flow.py` and
`autohide-probe.py` run on the phone; `tests/smoke/run.py` covers the state machine headless.
Not tested: Maliit keyboard while hidden beyond urlbar focus, long real-world pages, RTL.
