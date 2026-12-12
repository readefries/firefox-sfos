# about:reader: clamp control panels and pre blocks to the viewport

- **Suggested Product::Component:** Toolkit :: Reader Mode (derive/confirm with `./mach file-info bugzilla-component toolkit/themes/shared/aboutReader.css`)
- **Summary (bug title):** Reader view text and colour controls are wider than the viewport on narrow windows
- **Type / severity guess:** enhancement / S4
- **Status:** needs screenshots  (readiness: medium)
- **Depends on:** none
- **Filing advice:** File one bug per page, See Also 1579348. Attach before/after screenshots at 361 CSS px.
- **Files:** `toolkit/themes/shared/aboutReader.css`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)

## Description

**Problem.** `#text-layout-controls` is a fixed 340px and `#color-controls` 400px wide, wider than a 361 CSS px viewport; long `pre` lines are clipped.

**Fix.** `width: min(340px, calc(100vw - 100px))`, `width: min(400px, calc(100vw - 64px))`, and `overflow-x: auto` on `.moz-reader-content pre`.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- CSS only; widths above the breakpoint are unaffected.

## Testing done / not done

Not verified in this session; needs before/after screenshots.

## Tests upstream would want

No upstream tests for narrow layouts; offer before/after screenshots at 361 and 480 CSS px.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1579348](https://bugzilla.mozilla.org/show_bug.cgi?id=1579348) | [meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker | UNCONFIRMED (meta) | tracker for narrow/phone layouts |
| [1579392](https://bugzilla.mozilla.org/show_bug.cgi?id=1579392) | [meta] improve experience for mobile touch screens | RESOLVED INACTIVE | older tracker |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug 1579348
- Steps: Tracker.
- Observed: -
- Verdict: **not applicable**
- Evidence: -

### Our own failure
- Steps: Open a readerable page at 361px, open the text/colour controls.
- Observed: Not run.
- Verdict: **unverified**
- Evidence: -

## Suggested reviewers

(Reader Mode reviewers; verify)

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
