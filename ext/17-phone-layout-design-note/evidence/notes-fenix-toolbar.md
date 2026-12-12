# fenix-toolbar

## Changes (uncommitted, in tree)
- browser/app/profile/firefox.js: new pref `browser.phone-layout.bottom-toolbar` (default false). rpm/sfos.js sets it true.
- browser-shared.css (end, new @media phone-layout + bottom-toolbar):
  - `#navigator-toolbox {order:1}` moves the toolbox below #browser (body is a flex column); `#nav-bar {order:1}` keeps the nav bar below notification bars inside the toolbox.
  - `.urlbarView:popover-open {position-area: block-start span-all}`: the urlbar results (anchor-positioned popover) open upward and span the full window width.
- panelUI-shared.css (after the `[touchmode]` rule): under phone-layout, app menu / widget / page-action / overflow / unified-extensions panelviews (and webext popups in the widget panel) are `100vw - 2px` wide; `.webextension-popup-browser` is width/min-width 100% !important (extension sets inline px sizes).
  - The old `min(25em, 100vw - 24px)` rule in browser-shared.css was removed: it never won (panelUI-shared.css loads later with equal specificity, and `#appMenu-popup[touchmode] panelview` min-width beat `min-width:0`; appmenu measured 400px wide at 361px window).

## Verified (headless on phone, notes/fenix-toolbar/{deploy.sh,m.py,panel.py}, private install ~/ffsfos-fenix-toolbar, marionette 2858)
- 361x795: toolbox y=662..795, #browser 0..662; urlbar results popover spans x -4..365 incl. shadow, y 113..760 above the bar (screenshot u3.png).
- app menu view 359px wide at x=1 (was 400); unified extensions view 359 (was 464); test extension popup (ext/) browser 359px wide, view x=0.7 within 361 window.
## Not verified
- Real Wayland xdg_popup placement (headless popups report screenX 0 and don't render in screenshots); relies on the positioner's flip/slide constraint adjustment (notes/mobileui.md says lipstick honours it) so panels from the bottom bar open upward.
- Not true bottom *sheets* (panels still anchor to their button, just full width). Popup height not capped specially.
- Existing profiles: pref default false unless rpm/sfos.js is deployed.
- Pre-existing stylelint errors in the phone-layout block (:has, alltabs badge tokens) untouched.
