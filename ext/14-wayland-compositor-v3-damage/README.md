# GTK/Wayland: accept wl_compositor v3 and fall back to wl_surface_damage

- **Suggested Product::Component:** Core :: Widget: Gtk (derive/confirm with `./mach file-info bugzilla-component widget/gtk/WaylandSurface.cpp`)
- **Summary (bug title):** Firefox does not start on Wayland compositors that only offer wl_compositor v3
- **Type / severity guess:** enhancement / S4
- **Status:** downstream by default: probably declined upstream (bug 1644312)  (readiness: low)
- **Depends on:** none
- **Filing advice:** Do not file. At most a comment on 1644312 (WONTFIX) noting a v3 fallback patch exists; it was declined because `wl_surface_damage_buffer` needs v4.
- **Files:** `widget/gtk/WaylandSurface.cpp`, `widget/gtk/nsWaylandDisplay.cpp`
- `patch.diff` is a minimal diff against BASE

## Description

**Why probably not.** Bug 1644312 declined v3 support: v4 is needed for `wl_surface_damage_buffer()`. Few current compositors are v3; only legacy Qt compositors (lipstick) need it.

**What the fork does.** `nsWaylandDisplay` binds `wl_compositor` at `MIN(version, 4)` instead of skipping it when version < 4; `WaylandSurface` uses `wl_surface_damage()` (whole surface) when the bound version is < 4.

**Risks upstream would raise.** Whole-surface damage is wasteful; more code paths to test.

## Environment / repro steps

- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.
- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), `wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, `android_wlegl` (libhybris); no text-input protocol.
- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.

Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

Damage precision on v3; other v4-only requests in widget/gtk are not covered.

## Testing done / not done

Fork runs on lipstick (v3) with this. Not tested on other v3 compositors.

## Tests upstream would want

n/a

## Tracker

Blocks: 1579348, 635134 (set `blocked=` in the enter_bug URL; 1579348 already depends on 635134, so the second is redundant but harmless). Checked 2026-12-12 among the 1103 dependents of 635134: 1505164 (WONTFIX, "use correct version of wayland interface", 2018) and 2008777 (FIXED 2026, "firefox should not bind server version of globals": bind min(server, supported)) are related context, not duplicates; 1694258 (MOVED, black screen on PinePhone/weston) is another phone report. None covers wl_compositor v3.

## Related bugs

| Bug | Title | Status (checked via Bugzilla) | Relation |
|---|---|---|---|
| [1644312](https://bugzilla.mozilla.org/show_bug.cgi?id=1644312) | [KDE] Firefox won't launch with Wayland v.3 wl_compositor | RESOLVED WONTFIX | same root cause |

## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

### Bug 1644312
- Steps: Run Firefox under a Wayland compositor advertising `wl_compositor` v3; observe a protocol error / failure to start.
- Observed: Not run on device (phone unreachable). By code reading of BASE `nsWaylandDisplay` the compositor is only bound for version >= 4, the same family. No v3 compositor on the host.
- Verdict: **same bug (by code reading; not reproduced)**
- Evidence: widget/gtk/nsWaylandDisplay.cpp

## Suggested reviewers

stransky

**Verified 2026-12-12 (code reading + existing device evidence): verified, hold.** `global_registry_handler` binds `wl_compositor` only at version >= 4 (BASE and `origin/main`); the only v4-only request is `wl_surface_damage_buffer` in `WaylandSurface.cpp`. lipstick advertises `wl_compositor` v3 (wl.log). Patch applies to `origin/main`. Bug 1644312 is WONTFIX (comment 11: needs v4), so do not file; 1633989 is NEW (popup tracker).
**Reviewers (file-info, Herald):** primary `r?#gtk-reviewers`; alternate `r?stransky`. Component: Core::Widget: Gtk.

## Before filing checklist

- [ ] Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.
- [ ] Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).
- [ ] Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.
- [ ] Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).
- [ ] Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.
- [ ] Do not attach `evidence/` files with device paths or user names; they are internal.
