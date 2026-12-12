# about:preferences: tighter margins at <=480px

- **Suggested Product::Component:** Firefox :: Settings (derive/confirm with `./mach file-info bugzilla-component browser/themes/shared/preferences/preferences.css`)
- **Summary (bug title):** about:preferences wastes horizontal space at 480px and narrower windows
- **Type / severity guess:** enhancement / S4
- **Status:** ready after screenshots; CSS-only  (readiness: medium)
- **Depends on:** none
- **Filing advice:** File one bug per page, See Also 1579348. Attach before/after screenshots at 361 CSS px.
- **Files:** `browser/themes/shared/preferences/preferences.css`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)

## Description

**Problem.** At <=480 CSS px the `moz-page-nav` start margin and main content padding keep desktop values, leaving a 254px content column at 361 CSS px.

**Fix.** `@media (max-width: 480px)` rules: smaller `--page-nav-margin-inline-start` for `#categories` and `padding-inline: var(--space-small)` for `.main-content`. Column grows 254 -> 298px.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- CSS only; widths above the breakpoint are unaffected.

## Testing done / not done

Fork device, headless Marionette at 361px (`evidence/notes-fenix-aboutpages.md`): no horizontal overflow on several categories. Not tested: RTL, high zoom.

## Tests upstream would want

No upstream tests for narrow layouts; offer before/after screenshots at 361 and 480 CSS px.

## Tracker

Blocks: 1579348, 1579392 (set `blocked=` in the enter_bug URL; 1579392 is RESOLVED INACTIVE, so only 1579348 is a live tracker). Checked 2026-12-12: 1579348's dependents are 635134, 1579352 (DUPLICATE) and 1579392; 1579392's only dependent is 1655219. No dependent matches this chunk.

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
- Steps: 361px window, open about:preferences.
- Observed: 254px column before, 298px after.
- Verdict: **reproduced earlier on device (not today)**
- Evidence: evidence/notes-fenix-aboutpages.md

## Suggested reviewers

(Settings reviewers; verify with find-reviewer)

**Verified 2026-12-12 (device, dev copy libxul built 2026-12-12 09:39; headless 361px, CSS on/off, `evidence/device-2026-12-12/`):** `.main-content` 298 vs 254px, nav margin 0.25rem vs 40px, no overflow; same on `#privacy`. **Verdict: verified.** No existing bug found for this. Upstream stance (bug 2027520): windows below ~500px are not supported; argue from zoom (300% on 1280px is ~427 CSS px) and accessibility.
**Reviewers (file-info, Herald):** primary `r?#settings-reviewers`; alternates `r?#desktop-theme-reviewers`. Component: Firefox::Settings (file-info says Firefox::Theme for the CSS file).

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
