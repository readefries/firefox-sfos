# Text editing / predictive-text duplication (investigation)

## Wiring
`GTK_IM_MODULE=maliit` -> our own `maliit-im/im-maliit.so` (GtkIMContext speaking the maliit-server
D-Bus peer protocol; lipstick has no text-input protocol). Gecko's `IMContextWrapper` is the stock
GTK path. Jolla keyboard is in predictive mode: while typing it sends `updatePreedit(word)`, taps on a
suggestion send `commitString(word + " ", 0, 0)`. That path (type, suggestion) works.

## Reproduced on device (notes/input/, dev copy ~/ffsfos-input, real keyboard, real taps via tap.py)
Page: `notes/input/page.html`; logs: `maliit-im.log` (MALIIT_IM_LOG), `ime.log.moz_log`
(MOZ_LOG=IMEHandler:5), `page.out` (beforeinput/input/composition events).
Type `Recieve`, tap the end of the word, press Backspace 3x, type `ie`, tap suggestion `Receive`:
field ends as `ReciReceive`, then one more Backspace gives `ReciRReceive`.

After a Backspace the keyboard re-opens the word before the caret as preedit:
`keyEvent(BS)` immediately followed by `updatePreedit('Reciev', [..], -6, 6, -1)`
(replacementStart=-6, replacementLength=6). The module turns that into
`delete-surrounding(-6, 6)` + preedit. Gecko:

```
OnDeleteSurroundingNative(aOffset=-6, aNChars=6)
DeleteText(), FAILED, aOffset is too small for current cursor pos (computed offset: -1)
OnStartCompositionNative / GetCompositionString="Reciev"   <- preedit applied anyway
```
The caret was at 5 ("Recie"): the keyboard's replacement offsets are computed from a text model that
lags the field by one edit. The delete fails, but `ctx_replace_surrounding()` ignores the return
value and the preedit/commit is inserted regardless -> old word fragments ("Reci") stay and the
re-typed word is appended ("ReciReceive").

## Root cause (hypothesis, well supported)
1. Ordering/staleness: a Backspace `keyEvent` is injected with `gdk_event_put` (async) and the
   following `updatePreedit`/`commitString` replacement is applied synchronously in the D-Bus
   handler; the surrounding text pushed to the keyboard (`push_idle`, `updateWidgetInformation`) is sent
   from an idle and comes from Gecko's parent-side cache, which updates only after the async content
   notification (e10s). The log shows a push with `'Recieve', cursor 7` right after the BS key was
   queued. Qt apps handle the key synchronously, so the keyboard's model is always current.
2. Failure handling: the module ignores `delete-surrounding` failure and still commits/sets preedit,
   turning an inconsistent state into duplicated text. Gecko's own `DeleteText` also rejects (rather
   than clamps) out-of-range requests.
Not the cause: focus/surrounding retrieval itself (GetCurrentParagraph succeeds, offsets UTF-16->UTF-8
conversion is right), and plain preedit typing / suggestion commit (all correct in the log).

## Candidate fixes (none implemented; not small enough to verify safely in this pass)
- Downstream (maliit-im, recommended first): (a) on `delete-surrounding` failure drop the
  accompanying preedit/commit text, or fall back to clamping to the available chars; (b) serialize
  server calls: after a synthesized key, defer later `updatePreedit/commitString` until the key was
  processed and fresh surrounding text arrived (e.g. wait for the next retrieve-surrounding/selection
  change, bounded by a short timeout), and push state immediately after key events rather than in idle;
  (c) handle Backspace without a key event: translate to `delete-surrounding(-1,1)` and ignore the
  keyboard's re-open preedit when the offsets do not match the current surrounding.
- Alternative: report `predictionEnabled=false` / `maliit-inputmethod-hints` NO_PREDICTIVE_TEXT so the
  keyboard never re-opens words (no duplication, but loses autocorrect). Quick workaround, easy to
  ship behind an env/pref.
- Upstreamable (Gecko): make `IMContextWrapper::DeleteText` clamp instead of failing - speculative,
  and reviewers will prefer IM-side fixes; not recommended.

## Practical notes
- The phone screen is shared; other agents' windows steal focus (visibility=0 in ff.out). Coordinate
  via ~/ffsfos-input/screen-busy.
- Keyboard geometry for tap.py (portrait, 1032x2272): suggestion strip y~1500, rows y 1690/1830/1980,
  space y 2100; never tap y>2150 (nav gesture area). Content y = css*2.857 + 69.

## Fix (maliit-im/im-maliit.c) and laptop comparison

Laptop: GTK_IM_MODULE/QT_IM_MODULE/XMODIFIERS are empty, no ibus/fcitx, so GTK's own
text-input/simple path is used; surrounding text and deletes are serialized inside the IM
context and Gecko sees keys as IME-processed, so the "aOffset is too small" DeleteText
failure does not arise. maliit-im is only built for the aarch64 sysroot and only loaded via
GTK_IM_MODULE=maliit on the phone; Gecko is unchanged (nothing in widget/ or toolkit/ refers to it).

Module changes:
1. delete-surrounding failure => the accompanying preedit/commit is dropped and state resynced.
2. Key barrier: after a synthesized key (e.g. Backspace), server commit/preedit/key calls are
   held until Gecko's reset reaction (or 300 ms), and that reset is not forwarded to the server.
3. A "reopen word" updatePreedit whose word does not match the text before the caret
   (the keyboard's model lags one edit) is dropped and the server is reset so it forgets it.

Verification on the phone (recieve, 3x Backspace, type "ie", tap suggestion): before the fix
the field became "RecieRecie..."; after it the field is "Reci"+typed text with no duplicated
fragments. Limitation: a stale re-open is dropped, so the keyboard may not re-open the word.
