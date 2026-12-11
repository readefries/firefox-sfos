# fenix-home: about:home + Reader View at 361px

Changes (firefox tree, uncommitted):
- newtab `_Grid.scss`: below $break-point-small the nova container becomes a single flex column (was 3-col grid, scrollWidth 679).
- newtab `nova/_TopSites.scss`: 4 columns, no negative margin at narrow width.
- `toolkit/themes/shared/aboutReader.css`: `pre` overflow-x:auto; settings popups capped to viewport width.
- `rpm/sfos.js`: homepage about:home, newtabpage.enabled true (defaults only; existing profiles keep old values).

Verified (headless on device, 361x795, Marionette): about:home scrollWidth 361; reader view opens via urlbar button, popups open with scrollMaxX 0. Screenshots in notes/fenix-home/ (n5, r4, r5).

Not verified: real screen/touch, story cards with network, dark theme, RTL, packaged RPM.
Harness gotchas: Marionette needs browser.newtabpage.activity-stream.testing.shouldInitializeFeeds=true and marionette.prefs.recommended=false or about:home renders empty.
Reader: text column only ~232px because of 64px --body-padding (left toolbar); left as designed. about:reader typed directly for file:// fails; use the button.
Tradeoff: CSS media-query override rather than reworking the grid.
