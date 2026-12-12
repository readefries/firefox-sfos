# Link actions on touch: UX recommendation

Goal: a touch equivalent of the desktop right-click menu (open in new tab, open in background tab, copy link, share, save link,
copy text, select text, image actions) with a clear way to tell "I want an action" from scrolling, dragging or selecting text.
The fork is single-window and touch-only; `rpm/sfos.js` currently sets `apz.longtap_contextmenu.enabled=false`
(and `ui.click_hold_context_menus=false`) so a long press never opens a menu and only selects a word.

Status of every claim is marked **[tree]** (read in the Firefox tree at `bf2ea7000c1c`), **[device]** (measured on the phone for this
document) or **[reported]** (from the earlier research, not re-verified here).

## 1. Evidence

### 1.1 Other touch browsers (all [reported], not re-verified; no network use)

| Browser | Trigger | Result |
|---|---|---|
| Sailfish Browser (`sailfish-components-webview` `ContextMenu.qml`) | long press | Full-screen overlay with link title/URL; actions new tab, share, copy link, copy text, save link, image actions. Special handling for `mailto:`/`tel:`/`sms:`/`geo:`; `javascript:` links excluded. |
| Angelfish | long press | Menu at the request position: new tab, bookmark, save, copy; image: open, save, copy image, copy image link. |
| Lagrange | 500 ms hold, 10 logical points slop | Stationary hold synthesizes a right click; link -> link menu, non-link content -> text selection. Pinch or an existing drag bypasses it. |
| Firefox Android | long tap | Link: new tab, copy, share, bookmark. Selected text has its own actions. |
| Fenix | long press | Context sheet (bottom sheet) with the same actions. |
| Safari | touch and hold | Link preview + actions. |
| Chrome Android | long press | Sheet with link/image actions (download link, ...). |
| GNOME Web | - | Touch behaviour unverified. |

Common pattern: ~500 ms hold, a few mm of slop, the sheet/menu lists *link-specific* actions first, and a long press on a link wins over
word selection (Lagrange is the exception: it selects text only on non-links).

### 1.2 Mechanisms in the Firefox tree [tree]

* **Gesture detection** is in APZ, not in content: `GestureEventListener` (`gfx/layers/apz/src/`) arms a long-tap timer on the first
  touch-down. The delay is `ui.click_hold_context_menus.delay` (500 ms, despite the name; it is shared with the click-hold and
  AccessibleCaret code). Moving more than `apz.touch_start_tolerance * DPI` (0.1 in) cancels it (`MoveDistanceIsLarge`),
  as does a second finger, a fast fling in progress, or `touchend`. The same tolerance decides when a pan starts.
* On timeout APZ sends `TapType::eLongTap` to the content process. `APZEventState::ProcessLongTap` first synthesizes a `mousemove`,
  then, **only if `apz.longtap_contextmenu.enabled`**, a `contextmenu` event. If it was not prevented (a menu is open), the touch
  block is marked consumed and a `touchcancel` is sent to the page; otherwise it dispatches `eMouseLongTap`, which the
  AccessibleCaret event hub (`layout/base/AccessibleCaretEventHub.cpp`) turns into word selection + carets.
  So on the desktop-style build the two outcomes are: context menu (pref on) or selection (pref off) from the same 500 ms timer.
* **Context menu**: `ContextMenuChild` (`browser/actors/`) collects the target data on `contextmenu`; `ContextMenuParent` re-dispatches
  a synthesized `contextmenu` `PointerEvent` (it keeps `pointerType: "touch"`) and calls `popup.openPopupAtScreen(...)` on
  `#contentAreaContextMenu`. The menu items live in `browser/base/content/browser-context.inc.xhtml`, are shown/hidden by
  `nsContextMenu.sys.mjs` (`initItems`), and the commands are wired in `browser-context.js`.
* `ui.click_hold_context_menus` (default false) is a *mouse* feature (`EventStateManager`: a held button opens the menu) and the
  back/forward button history menus (`SetClickAndHoldHandlers`). It is not the touch path and needs no change.
* **Selection carets**: `layout.accessiblecaret.enabled_on_touch` (default true) enables carets when touch events are on
  (`PresShell::AccessibleCaretEnabled`); `layout.accessiblecaret.hide_carets_for_mouse_input` (true) hides them for mouse-sourced
  selections only. Our build has `dom.w3c_touch_events.enabled=1`, so carets are on.
* Phone panels: `PhoneLayout.sys.mjs` `panelPlacement()` re-anchors the panels listed in `TOOLBOX_PANELS` to `#navigator-toolbox` with
  `before_start` when `browser.phone-layout.bottom-toolbar` is on (so they grow upwards from the bottom toolbar), and
  `browser/themes/shared/phone-layout.css` gives those panels `--panel-width: calc(100vw - 2 * var(--phone-panel-margin))`,
  square corners, no shadow, and 48px rows (`.subviewbutton { min-height: 48px }` for the app menu and tab tray).
  `#contentAreaContextMenu` is **not** in that list, so it is still a desktop-style menupopup at the finger.
* There is no "share" item in the desktop menu (only `context-sendlinktodevice`, which needs Sync) and no separate "open in background
  tab" item: *Open Link in New Tab* follows `browser.tabs.loadInBackground` (default **true**, i.e. background).
  `nsContextMenu.openLinkInTab` calls `openLinkIn(url, "tab", ...)`, so a foreground/background pair needs explicit `inBackground`.

### 1.3 On-device measurements [device]

Setup: dev copy `~/ffsfos/firefox` with a throw-away profile (`MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 --marionette`, not the installed
`/opt/firefox-sfos`), a local test page with a link, a paragraph, an image, an input and blank space, logging
`touchstart/move/end/cancel`, `contextmenu`, `click`, `selectionchange` and `scroll` with timestamps relative to `touchstart`.
Touches were injected on `/dev/input/event5` by a small script derived from `tools-ft/tap.py` (down / hold / move steps / up), under
`flock /tmp/phone.lock`, y offset +67. Window 361x765 CSS px, dpr 2.857, `displayDPI` 363, i.e. 1 CSS px = 0.18 mm and 1 mm = 5.5 CSS px.
Prefs: `apz.longtap_contextmenu.enabled` true unless stated. The dev copy was killed by PID afterwards.

| Case | Result |
|---|---|
| Hold 300, 400, 450 ms on link | Normal tap: `click`, page navigates. No menu. |
| Hold 600 / 900 / 1200 / 1800 ms on link | `contextmenu` at **497-526 ms** after `touchstart` (always the 500 ms timer, regardless of how long the finger stays), then `touchcancel` (+20-75 ms), then the word under the finger is selected (`selectionchange`, +5 ms). No `click` on release. Menu open. |
| Same on paragraph, image, input, blank page | Same timing; `contextmenu` target is `P`, `IMG`, `INPUT`, `BODY`. Menu open. |
| Pref **off**, hold 1200 ms | No `contextmenu`; selection at ~515-535 ms for link text (`example`), paragraph word, input word; none for image/blank. No menu, no `click`. |
| Move (any size, 2 to 60 device px = 0.1 to 3.4 mm) after touch-down, then hold | **Long press never fires**; no `click` either. Tolerance 0.1 in = 36 px should have allowed ~36 px. Still cancelled at 2 px, and with `apz.touch_start_tolerance=0.3` (= 109 px) even at 60 px. Cause not identified (see risks); the tolerance pref is not the limiting factor here. |
| Hold 400 ms then slide 300 px | Pans the page (scroll), no menu. |
| Hold 1000 ms (menu already open) then slide | Menu stays; no scroll (touch block consumed). |
| Swipe starting on a link | Scrolls immediately; no `click`, no menu. |
| Menu contents (phone layout, current build) | Link: Open Link in New Tab, New Window, Mini Window, Private Window, Split View, Copy Link, Copy Clean Link, Save Link As, Bookmark Link, Search for "...", Preview, + dev items. Image: View Image, Save Image As, Copy Image, Copy Image Link, Send Image, + dev items. Text/blank: Back/Forward/Reload/Bookmark, Save Page, Select All, Screenshot, View Source, ... Input: Undo, Redo, Cut, Copy, Paste, Delete, Select All, Spell check. |
| Menu geometry | 280-290 CSS px wide, 260-400 CSS px tall, rows **30 CSS px = 5.5 mm** (too small for a thumb; the phone CSS already uses 48 CSS px = 8.8 mm for the app menu), opens at the finger (link case: top edge at the finger, covering the link). |
| Text menu | Built *before* the word is selected: `Copy` is **not** offered after a long press on text (selection arrives ~5 ms after the menu is built). |

Correction to the earlier finding ("a 1500 ms hold fires `contextmenu`"): with the pref on the event fires at the 500 ms mark. The
1500 ms hold used earlier was simply longer than needed.

## 2. Recommended design

### 2.1 Gesture

One timer, three outcomes, decided by *where* the press is and *what the finger does*:

| Finger does | Outcome |
|---|---|
| Moves more than the slop before the timer fires | Scroll/drag/pinch wins; nothing is armed. |
| Lifts before the timer | Tap (click), unchanged. |
| Stays within the slop until 500 ms, **on a link or image** | Link/image sheet. The link also stays visually marked. |
| Same, on **selectable text** (not a link) | Word selection with carets (as today); the carets' own toolbar offers Copy/Select all. |
| Same, in an **editable** field | Platform behaviour: caret/selection + Paste bubble (the sheet shows editing actions only when the target is not handled by carets). |
| Same, on blank page / media | Page sheet (shorter list). |

* **Threshold 500 ms** (Gecko default; Chrome, Lagrange and Android agree). Do not go below 400 ms: the measured tap/hold boundary is
  the timer itself and a slow tap on touch screens is 150-300 ms.
* **Slop**: 10 CSS px (about 1.8 mm; Lagrange: 10 logical points). The current behaviour (cancel at >= 2 device px) is not
  usable with a real finger; this must be fixed or replaced (see section 3, risk 1).
* **Feedback**:
  1. The default `:active` styling on the link at touch-down (instant, already there on most sites).
  2. At ~150 ms start an "arming" cue on the link only: a rounded 2 px accent outline growing to full opacity at 500 ms
     (`prefers-reduced-motion`: no animation, just the final outline at 500 ms). Doubles as the cue that the gesture will act on the link
     and not select text.
  3. At 500 ms a short haptic tick if available. On Sailfish haptics go through ngfd (`com.nokia.NonGraphicFeedback1.Backend`, event
     such as `pulldown`/`press`). **Unverified** that it is reachable from the sailjail profile: `FirefoxSfos.permission` only
     lets Firefox own/talk to `org.mozilla.firefox_sfos.*`, so it would need an extra `dbus-user.talk` line (and a sandbox review).
     Without it, rely on the visual cue; `navigator.vibrate` was not checked for a Linux/GTK backend.
  4. After the sheet appears, the touch is cancelled (the existing `touchcancel`), so lifting the finger does not click the link.
* Page `contextmenu` handlers are honoured as on desktop (a page that calls `preventDefault()` gets no sheet); a long-press
  on a map/canvas that handles touch itself is not hijacked because `touchcancel` is only sent when the menu opens.

### 2.2 UI: bottom sheet, not a popup at the finger

Recommendation: **a bottom sheet** that rises from the bottom toolbar, in the same style/placement as the existing phone panels.

Why:
* The toolbar is at the bottom and every other phone panel (app menu, tab tray, page actions) already hangs off it with
  `before_start`; one consistent place and width, and the thumb is already there.
* A popup at the finger covers the link and the text being acted on (measured: link menu top edge at the finger), may need flipping near
  screen edges, and 280 CSS px wide popups cannot hold a readable URL.
* A sheet can show the full URL in a header, which is the single most useful thing for deciding whether to open a link
  (Sailfish Browser, Fenix and Chrome all do this).
* Popup-near-finger remains right for *selected text* (the carets' own bubble) and for editable fields.

Layout:

```
+--------------------------------------+
|                                      |
|   page (dimmed, link outlined)       |
|     ┌──────────────────────┐         |
|     │ Link text here       │ <- outline kept on the link
|     └──────────────────────┘         |
|                                      |
+======================================+  <- sheet, width = 100vw - margins,
| example.org                          |     max-height 75vh, scrolls if longer
| https://example.org/path/to/page?q.. |  <- header: host bold, URL 2 lines, middle-ellipsis
|--------------------------------------|
| ⧉  Open in new tab                   |  48 CSS px rows (8.8 mm), full-width tap targets
| ⤓  Open in background tab            |
| ⧉  Copy link                         |
| ⇪  Share link                        |
| ★  Bookmark link                     |
| ↓  Save link                         |
| ▭  Copy link text                    |
| ✎  Select text                       |
|--------------------------------------|
| ⊘  Private tab                       |  (only if shown at all)
+======================================+
| [<] [>] [ url bar ...... ] [+] [3] [≡]|  bottom toolbar stays visible below the sheet
+--------------------------------------+
```

Behaviour: tap outside or the Back key/gesture dismisses; opening an item closes the sheet; the sheet never needs a second long
press; the page does not scroll while it is open.

### 2.3 Items and order per target

Order = frequency of use on a phone, safest/most reversible first, destructive/rare last, separators between groups.
Row labels use the existing Fluent strings where they exist.

| Target | Items (top to bottom) |
|---|---|
| **Link** (`http(s)`, `ftp`, `file`, ...) | Open in new tab; Open in background tab; Copy link; Share link; Bookmark link; Save link; Copy link text; Select text; (Open in private tab) |
| **Link on an image** | Link items above, then a separator, then the image items |
| **`mailto:`** | Copy email address; Share; Select text. (no "open in tab") |
| **`tel:` / `sms:`** | Copy phone number; Share; Select text. |
| **`geo:`** and other external protocols | Copy link; Share. |
| **`javascript:`** | no sheet; plain page behaviour (as Sailfish Browser). |
| **Image** | Open image in new tab; Save image; Copy image; Copy image link; Share image; (Search/describe items stay hidden) |
| **Video/audio** | Play/Pause; Mute; Loop; Controls; Open in new tab; Save; Copy URL |
| **Selected text** | Handled by the selection carets' own bubble: Copy; Search; Share; Select all. If the selection is inside a link, add the link items below a separator. |
| **Editable** | Caret/selection bubble: Cut, Copy, Paste, Select all; Undo/Redo and Spell check only in the sheet. |
| **Plain page** | Back, Forward, Reload; Bookmark page; Select all; Save page; Share page. |

Hidden entirely in the phone layout: View Source, Inspect (and a11y), Take Screenshot (lives in the page menu), Open in
New Window/Mini Window/Split View (single-window fork), Search with ... items, Look Up, Send to device unless Sync is signed in.

### 2.4 Accessibility

* Rows keep `menuitem` semantics (role, label, shortcut-less), 48 CSS px minimum, focus ring in forced-colors/high-contrast
  (use system colours; the outline cue must not depend on colour alone: use border width + style, not only hue).
* The sheet is exposed as a menu with the header as its accessible name; keyboard users (Maliit hardware keyboard) keep
  `Menu` key / Shift+F10 and arrow navigation; Escape closes.
* `prefers-reduced-motion`: no growing outline and no slide-in; the haptic is optional and off with the system "touch feedback" setting.
* Gesture-free route: the `Menu` key / Shift+F10 on a hardware keyboard opens the same sheet for the focused link.
* Do not require a precise stationary hold: slop 10 CSS px, and a configurable delay (`ui.click_hold_context_menus.delay`, 500) so
  users with tremor or slow presses can change it.
* Header text must be selectable/zoomable like other chrome; long URLs ellipsize in the middle (keep host and the end visible).

## 3. Smallest implementation path

Phase 1 (front-end only; no C++; can be built with `./mach build faster`):

1. `rpm/sfos.js`: set `apz.longtap_contextmenu.enabled` to **true** (and drop the "no contextmenu" comment). This alone gives a
   500 ms long press -> context menu, and keeps long press on plain text selecting words only if nothing consumes the
   `contextmenu` (see item 5).
2. Place the menu like the other phone panels: in `PhoneLayout.sys.mjs` add `contentAreaContextMenu` handling alongside
   `TOOLBOX_PANELS`/`panelPlacement()`, and have `ContextMenuParent.sys.mjs` call `popup.openPopup(anchor, position)` instead of
   `openPopupAtScreen(...)` when `PhoneLayout.isActive()` (one small branch; `PhoneLayout` is already imported by `CustomizableUI`).
3. `browser/themes/shared/phone-layout.css`: add `#contentAreaContextMenu` to the width/margin/shadow rule used for the other panels,
   `menuitem { min-height: 48px }`, and `display: none` for the hidden items of section 2.3 (`#context-viewsource`,
   `#context-inspect`, `#context-inspect-a11y`, `#context-take-screenshot`, `#context-openlink` (new window), `#context-openlinkminiwindow`,
   `#context-openlinkinsplitview`, ...). Reordering: menupopup children are flex items, so `order` works if more is needed.
3b. Header: a `menuitem`/`label` (disabled, `#context-link-header`) that `nsContextMenu.initItems` (or a `popupshowing` listener in
   `browser-context.js`) fills with the host + URL when `onLink` and hides otherwise. Keep it out of `nsContextMenu` logic if possible
   by doing it from `PhoneLayout.decorateContextMenu(popup, gContextMenu)` called from the existing `popupshowing` handler.
4. Foreground/background pair: add `context-openlinkinbackgroundtab` to `browser-context.inc.xhtml` + a case in `browser-context.js` calling
   `gContextMenu.openLinkInTab(event, { inBackground: true })`; the existing item gets `inBackground: false` in the phone layout, or stay
   with the pref-driven default and only add the second item. Add the two Fluent strings in `browser/locales/en-US/browser/browserContext.ftl`
   (needs the usual `fluent-migration` review if existing IDs change; adding new IDs does not).
5. Text selection vs menu: with the pref on, the menu is built before the word is selected (section 1.3), so Copy is missing and there is
   no caret bubble. Options: (a) in `ContextMenuChild` skip the menu (`return`) when the target is not link/image/media/editable and
   let APZ fall through to `eMouseLongTap`; this needs APZ to not treat the event as consumed, i.e. the `contextmenu` event must
   be `preventDefault`ed by chrome only when a menu will open (see `PreventDefaultResult::ByChrome` in `APZEventState`); or (b) keep the
   menu everywhere but add `Select text` (select the word under the press from chrome, e.g. via the content actor)
   plus `Select all`. (a) is the better UX; (b) is the smaller patch.
6. Tests: extend `tests/smoke/run.py` with a check that a synthesized `contextmenu` on a link opens `#contentAreaContextMenu` as an
   in-window panel above the toolbox (reuse `check_panel`), and that hidden items are hidden.

Phase 2 (feedback and robustness; touches C++ or adds a content actor):

7. Slop/long-press reliability (see risk 1): either find why any move cancels the APZ long tap on this device or move recognition to
   a small JSWindowActor in the content process (`touchstart` capture, timer 500 ms, cancel on `touchmove` beyond 10 CSS px,
   multi-touch, `scroll`, `touchend`) which then asks `ContextMenuChild` to open the menu. This gives control of slop, delay and the outline cue
   (set an attribute on the link, style in a content stylesheet/UA sheet). More code, but the only way to get a visual
   cue before the menu without APZ changes.
8. Haptic (optional): ngfd over D-Bus from the parent process through `nsIDBusService`-style glue or a tiny helper; requires the sandbox permission and
   packaging review. Skip unless the cue in step 7 proves insufficient.
9. Share: Sailfish has no Web Share target for third parties from a sandbox without the Sharing/TransferEngine D-Bus names; unverified. Fallback: "Copy link" + the
   existing `navigator.share` path if `dom.webshare.enabled` ever gets a Sailfish backend. Until then, ship Phase 1 without "Share".

### Risks

1. **Slop** (measured, root cause unknown): any touchmove, even 2 device px (0.15 mm), cancelled the APZ long tap on the phone, and
   raising `apz.touch_start_tolerance` did not help, although `GestureEventListener::MoveDistanceIsLarge` reads it. Injected
   events step the position in one report; a real finger may differ, so this must be re-measured by hand (a real finger jitters 0.5-1 mm while
   holding). If real holds do fail, step 7 is mandatory. Not diagnosed: possible interaction with Wayland touch frames or
   `ui.touch.radius.*` retargeting; log `GEL_LOG` (`MOZ_LOG=apz.gesture:5`) to find out.
2. Enabling the pref turns every accidental 500 ms rest on the screen into a menu. The tap-hold timer already exists
   (it selects text today), but a menu is more intrusive than a selection; the slop and a dismissable sheet mitigate this.
3. The popup path on lipstick: popups need `widget.wayland.redirect-touch-to-popup`, already on in `sfos.js`; the existing panels work, and a menupopup
   anchored to the toolbox should behave the same, but the *dismiss by tapping outside* behaviour of a non-panel menupopup was not
   tested.
4. `ContextMenuParent` and `nsContextMenu` are upstream files that change often; keep the diff to a few lines, and do the rest in
   `PhoneLayout.sys.mjs` / `phone-layout.css` (already part of patch `0004-phone-layout-ui.patch`).
5. Single-window fork: "Open in new window" items are hidden by CSS only; if some other code path calls them, tabs still open. Verify
   with `notes/single-window.md`.
6. Haptics and Share depend on sandbox permissions that are not granted now.

## 4. Option comparison

| Option | UX | Cost | Verdict |
|---|---|---|---|
| A. Pref on, stock menu at the finger | Works today (500 ms), but small 30 px rows, covers the link, no URL header, desktop item set, no Copy after text press | Config only (`sfos.js`) | Interim only. |
| B. Pref on + phone-styled menu as a bottom panel (section 3, steps 1-6) | Consistent with the other panels, 48 px rows, trimmed items, URL header | Small front-end patch, no C++ | **Recommended first step.** |
| C. B + own long-press recognizer (JSWindowActor) with slop and link outline cue | Best feedback and no accidental/lost presses | Medium; new actor, more to test | Do if real-finger test shows slop problem (likely). |
| D. Fenix-style: long press only *highlights* the link, actions as a sheet with a drag-to-select-text mode | Clear text-vs-link distinction (two-stage) | Larger; selection model change | Later, if users still confuse selection and menu. |
| E. Disable the menu (today) | No accidents, no link actions at all | None | Not acceptable for the stated goal. |
| F. Per-link overflow button / "tap-and-hold shows peek" | Discoverable | Needs page-side UI; breaks pages | Rejected. |

## 5. Open questions / things to check on a real finger

* Real-finger hold stability (slop) and whether 500 ms feels right on this panel; confirm before choosing between B and C.
* Whether `contextmenu` on a menupopup anchored to `#navigator-toolbox` stays inside the 361 CSS px window (`widget.wayland.constrain-popups-to-window` is on).
* Sandbox permission for ngfd (haptics) and the Sailfish share D-Bus API.
* GNOME Web touch behaviour (unverified in the research).

## 7. Implementation status (Phase 1 + recognizer)

Implemented in patch 0006, all gated by `browser.window.phone-layout`:

- `#contentAreaContextMenu` is opened by `PhoneLayout.openContextMenu` as a bottom sheet anchored to `#navigator-toolbox`;
  `PhoneLayout.decorateContextMenu` fills the URL header, toggles the new items (Open in Background Tab, Copy Link Text, Select
  Text) and cancels the menu for `javascript:` links. Rows are 48 CSS px, window-related items are hidden in `phone-layout.css`.
- **Slop measured on the phone:** with APZ's own long-tap (`apz.longtap_contextmenu.enabled`) any finger movement, even 2 device px
  (~0.7 CSS px), cancels the long-press, which a real finger cannot avoid. So the Phase 2 recognizer was needed: `ContextMenuChild`
  starts a 500 ms timer (`ui.click_hold_context_menus.delay`) on a trusted single `touchstart` on a link/image, cancels on
  movement beyond 10 CSS px (`browser.phone-layout.longpress-slop`), multi-touch, `touchend` or `touchcancel`, then dispatches a
  `contextmenu` event and `preventDefault`s the `touchend` so the page gets no click. On-device: jitter up to 30 device px
  (~10.5 CSS px) opens the sheet, 60 px does not. APZ's own long-tap still handles text and editable fields, and is dropped when
  the recognizer already fired.
- **Text selection (long press on anything that is not a link, image, canvas or media):** the recognizer arms on every
  single touch whose `touchstart` the page did not `preventDefault`, with the same 500 ms delay and 10 CSS px slop. At
  the deadline it synthesizes `mouselongtap` (`window.synthesizeMouseEvent`, touch input source) which makes the AccessibleCaret
  event hub select the word and show the touch carets, then opens the sheet 100 ms later so it is built with the selection.
  APZ's own long-tap `contextmenu` (still enabled) is swallowed and `preventDefault`ed: it runs the recognizer early if it has not
  fired and stops APZ from selecting a word as well. The selection carets are enabled by `layout.accessiblecaret.enabled_on_touch`
  (default true; no pref change needed): on the phone, dragging the right handle extended the selection ("press" -> "press, long en").
  The sheet is not modal for the carets: tapping outside closes it, the tap is consumed (no click on a link underneath) and the
  selection and handles stay.
- **Pruned sheet** (`PhoneLayout.pruneContextMenu`, marks items with `data-phone-pruned`, hidden by `phone-layout.css`):

  | Target | Items |
  |---|---|
  | Link | Open in New Tab, Open in Background Tab, Copy Link (or Copy Email/Phone Number), Save Link As, Bookmark Link, Copy Link Text, Select Text (plus the image items for a linked image) |
  | Image / canvas | Open Image in New Tab, Save Image As, Copy Image, Copy Image Link |
  | Video / audio | Play/Pause, Mute, Loop, Fullscreen, View/Save/Copy URL |
  | Selected text | Copy, Select All, Search |
  | Editable | Cut, Copy, Paste, Select All, spellcheck suggestions, Reveal Password |
  | Page | Back, Forward, Reload, Bookmark Page, Select All |

  Window, view source, inspect, save page, print, screenshot, translate/AI, frame and "send to device" items never appear.
  Items from extensions, the password manager and the spellchecker are left alone.
- Verified on the phone with `tools-ft/lptest.py` (physical touch via `tap.py`): the item list per target, selection of the word,
  handle drag, `javascript:` links open nothing, outside tap dismisses. Not verified: that the carets are drawn (Marionette
  screenshots do not include them; `MOZ_LOG=AccessibleCaret:5` shows `UpdateCaretsForSelectionMode`), Copy putting text on the
  Wayland clipboard (the clipboard could not be read back from Marionette), Search opening a tab, haptics.
- Not done: Share item (no share service), link outline feedback.
