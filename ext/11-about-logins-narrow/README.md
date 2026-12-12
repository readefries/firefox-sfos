# about:logins: single-column layout and wrapping header at <=480px

- **Suggested Product::Component:** Firefox :: about:logins (derive/confirm with `./mach file-info bugzilla-component browser/components/aboutlogins/content/aboutLogins.css`)
- **Summary (bug title):** about:logins list and details do not fit side by side at 480px and narrower
- **Type / severity guess:** enhancement / S4
- **Status:** needs a back-navigation story before filing  (readiness: low)
- **Depends on:** none
- **Filing advice:** File one bug per page, See Also 1579348. Attach before/after screenshots at 361 CSS px.
- **Files:** `browser/components/aboutlogins/content/aboutLogins.css`, `browser/components/aboutlogins/content/components/login-item.css`
- `patch.diff` is a minimal diff against BASE (**snapshot**: the live tree is being refactored)

## Description

**Problem.** about:logins uses a two-column grid; at 361 CSS px the Edit/Remove buttons of the detail pane are clipped.

**Fix.** Single-column grid (header / list 40% / detail) and wrapping header/padding in `login-item` at <=480px. Shipped in 0006 as in-place edits; the live tree moved the rules to `*-phone.css`.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

- CSS only; widths above the breakpoint are unaffected.
- Stacked layout has no back navigation, which a design review would want first.

## Testing done / not done

Fork device, headless 361px with a throwaway login: no overflow; list and detail stack. Not done: back navigation from detail to list when stacked.

## Tests upstream would want

No upstream tests for narrow layouts; offer before/after screenshots at 361 and 480 CSS px.

## Tracker

Blocks: 1579348, 1579392 (set `blocked=` in the enter_bug URL; 1579392 is RESOLVED INACTIVE, so only 1579348 is a live tracker). Checked 2026-12-12: no dependent of 1579348, 1579392 or 635134 matches this chunk.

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
- Steps: 361px window, about:logins with one login.
- Observed: Edit/Remove clipped before; fits after.
- Verdict: **reproduced earlier on device (not today)**
- Evidence: evidence/notes-fenix-aboutpages.md

## Suggested reviewers

(about:logins reviewers; verify)

**Verified 2026-12-12 on device (`evidence/device-2026-12-12/`): verified.** With the patch list/detail stack and Edit/Remove fit; with the old values `login-item` sits at L270-R510 and header/buttons overflow beyond 361px. Related FIXED bugs: 1626892 (login-item cropped when narrowed), 1576599 (small-width copy buttons). Same 500px caveat.
**Reviewers (file-info, Herald):** primary `r?#credential-management-reviewers`; alternate `r?#desktop-theme-reviewers`. Component: Firefox::about:logins.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
