# Document::GetViewportInfo: ignore meta viewport in chrome, about: and moz-extension: documents

- **Suggested Product::Component:** Core :: DOM: Core & HTML (derive/confirm with `./mach file-info bugzilla-component dom/base/Document.cpp`)
- **Summary (bug title):** With dom.meta-viewport.enabled on desktop, about: pages and chrome documents get a 980px viewport instead of the window width
- **Type / severity guess:** defect / S4
- **Status:** depends on narrow-window motivation (tracker 1579348)  (readiness: medium)
- **Depends on:** none
- **Filing advice:** New bug, See Also 1579348. Keep to the desktop touch/tablet use case with `dom.meta-viewport.enabled`.
- **Files:** `dom/base/Document.cpp`
- `patch.diff` is a minimal diff against BASE

## Description

**Problem.** With `dom.meta-viewport.enabled=true` on a non-Android build, documents without a viewport meta tag get the 980px default viewport,
including chrome documents, `about:` pages and extension pages. At 361 CSS px `about:preferences`, `about:addons` and `about:config` laid out at 980px and were scaled down.

**Fix.** In the `ignoreMetaTag` lambda of `Document::GetViewportInfo` (non-Android): treat chrome docs, `IsAboutPage()` and `moz-extension:` documents
like fullscreen ones (bug 1696717) and ignore the meta viewport. `patch.diff` is the ungated form; the live tree gates it by `dom.meta-viewport.ignore-in-internal-pages` (default false), which upstream may prefer to avoid.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Extension pages relying on a meta viewport lose it when the pref is on; no change when `dom.meta-viewport.enabled` is false.

## Testing done / not done

Fork device (headless Marionette, 361px): those pages lay out at 361 CSS px after the change, 980 before (`evidence/notes-mobileui.md`). Not tested: pinch zoom, extension pages.

## Tests upstream would want

A `layout/base/tests/mobile_viewport`-style test: with the pref on, `about:buildconfig` has `innerWidth` equal to the browser width.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1579348](https://bugzilla.mozilla.org/show_bug.cgi?id=1579348) | [meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker | UNCONFIRMED (meta, Core::Graphics) | tracker |
| [1579392](https://bugzilla.mozilla.org/show_bug.cgi?id=1579392) | [meta] improve experience for mobile touch screens | RESOLVED INACTIVE (Firefox::General) | older tracker |
| [1696717](https://bugzilla.mozilla.org/show_bug.cgi?id=1696717) | Bad interaction between fullscreen and viewport scaling | RESOLVED FIXED | precedent: meta viewport ignored in fullscreen |

## Reproduction of related bugs

Verified 2026-12-12 against the live tree and, where stated, on the phone (`ssh sailfish.usb`, Sailfish 5.2, lipstick). Device build: dev copy ~/ffsfos on phone, libxul.so built 2026-12-12 09:39:28; older than the pref-gated live tree (has widget.wayland.constrain-popups-to-window and apz.longtap_contextmenu.enabled; the redirect-touch, keep-popups, emulate-fullscreen and dom.meta-viewport.ignore-in-internal-pages prefs are absent, i.e. those chunks run ungated and cannot be toggled off).

### Bug 1579348
- Steps: Tracker; no steps.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Our own failure
- Steps: exp08: dev copy, window 361 CSS px wide, dom.meta-viewport.enabled=true; innerWidth of about: pages vs tagless pages.
- Observed: about:preferences, about:config, about:about: innerWidth 361 (fix active). Tagless data: page and about:blank: 980 (the unfixed behaviour any internal page without a viewport tag would get). width=device-width page: 361. Note about:blank is not treated as internal (980).
- Verdict: **reproduced the symptom class on device; fix-off not toggleable**
- Evidence: evidence/device-viewport-2026-12-12.log

## Suggested reviewers

Primary `r?botond` (touched the viewport code in 2025-02); alternates `r?emilio` (most lines of GetViewportInfo), `r?#dom-reviewers`.

Bugzilla component per `./mach file-info bugzilla-component`: **Core::DOM: Core & HTML**.

## Verification 2026-12-12

Verdict: **verified**.

Addition: about:blank still gets 980; decide whether to include it. The dev build is ungated, so the pref `dom.meta-viewport.ignore-in-internal-pages` in the live tree was not toggled.

## Blocks

Blocks: 1579348, 1579392 (1579348 Linux-phones tracker; 635134 Wayland port; 1633989 Wayland popup tracker; 1579392 mobile-touch tracker, which is RESOLVED INACTIVE: reopen or skip it at filing time). `enter_bug_url` carries `blocked=`.

Open dependents of those trackers checked 2026-12-12 for existing matches: none found among the open dependents.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
