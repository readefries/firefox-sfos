"""Chunk definitions for ext/. Consumed by gen.py."""

ENV = (
    "- Device: Jolla phone, Sailfish OS 5.2.0.22 (aarch64), 1032x2272 panel (~397 dpi), touch only.\n"
    "- Compositor: lipstick (Qt-based Wayland). Globals seen: `wl_compositor` v3, `wl_seat` v3 (pointer, keyboard, touch), "
    "`wl_subcompositor`, `wl_shm`, `xdg_wm_base` v6, `wp_viewporter`, `wp_fractional_scale_manager_v1`, `qt_*` extensions, "
    "`android_wlegl` (libhybris); no text-input protocol.\n"
    "- Firefox: 164.0a1 at upstream commit `bf2ea7000c1c2e28e75b0c9935a78f24705d3150` (BASE of the fork), cross-compiled for aarch64, "
    "GTK3 (Wayland only), run inside sailjail. Software WebRender unless stated otherwise.\n"
)

BEFORE_FILING = [
    "Re-run `./mach file-info bugzilla-component <file>` and the `find-reviewer` skill; the component here was derived from `moz.build` heuristics.",
    "Rebase `patch.diff` onto current `main` (it is a snapshot against BASE; widget/gtk, apz, Document.cpp, themes and front-end JS are being refactored concurrently).",
    "Keep Sailfish/lipstick only as the example environment; the summary should state the generic mechanism.",
    "Re-check Bugzilla for duplicates (searches in this README were done on the day the chunk was written).",
    "Run `./mach format` and `./mach lint` on the touched files; build on desktop Linux (x86_64), not only the cross build.",
    "Do not attach `evidence/` files with device paths or user names; they are internal.",
]

C = []


def chunk(**kw):
    kw.setdefault("no_patch", False)
    C.append(kw)


chunk(
    slug="01-glxtest-egl-optional-functions",
    title="glxtest: make eglQueryDeviceStringEXT / eglQueryDisplayAttribEXT optional",
    product="Core", component="Widget: Gtk",
    summary="WebRender is blocked (GLXTEST_FAILED) on EGL implementations without eglQueryDeviceStringEXT",
    bug_type="defect", severity="S3",
    files=["toolkit/xre/gfxtest/glxtest.cpp"],
    status="ready (small, self-contained)", readiness="high",
    depends_on=[], snapshot=False,
    filing="New bug; mention 1640053 (origin of the code) and 1751238 (same function family) as See Also.",
    description="""\
**Problem.** `get_egl_gl_status()` in `toolkit/xre/gfxtest/glxtest.cpp` bails out with
`libEGL missing methods for GL test` when `eglGetProcAddress("eglQueryDeviceStringEXT")` returns null. The function is
only needed at the very end, to find out whether the device is a software device (`EGL_MESA_device_software`) and to
read the DRM render node. EGL implementations without `EGL_EXT_device_base`/`EGL_EXT_device_query` (e.g. Android-style EGL
reached through libhybris on Sailfish OS with a Mali GPU) therefore fail the whole probe, and `GfxInfo` blocklists the hardware
features with `FEATURE_FAILURE_GLXTEST_FAILED` (WebRender falls back to software) although context creation and `glGetString` worked.

**Root cause.** The device-query entry points are in the mandatory "missing methods" check although they are only used inside one optional block.

**Fix.** Drop `eglQueryDeviceStringEXT` from the mandatory check and test both function pointers before the device block.
Behaviour on drivers that have the functions is unchanged; without them the software-device flag and render node are simply not recorded.
""",
    risks="""\
- Without the extension the software-device check cannot run. Mesa llvmpipe/softpipe export the extension, so the probe is not weakened for Mesa.
- No change for Mesa/NVIDIA (pointers non-null).
""",
    tested="""\
- Fork device (hybris EGL, Mali-G610): with this change (plus chunk 16) `about:support` reports WebRender; before: `WEBRENDER blocklisted FEATURE_FAILURE_GLXTEST_FAILED` (`evidence/notes-gpu.md`).
- Not tested on desktop Mesa/NVIDIA.
- Not re-run on the device in this session (phone unreachable).
""",
    tests_wanted="glxtest has no automated test. Manual check on desktop Linux: `about:support` Graphics section unchanged.",
    reviewers="Primary r?stransky; alternates r?emilio, r?#gtk-reviewers (checked 2026-12-12)",
    related=[
        (1640053, "Implement full EGL support for glxtest", "RESOLVED FIXED (Core::Graphics: Layers)", "origin of the code path"),
        (1751238, "UBSan build of firefox crashing under rr (eglQueryDeviceStringEXT returning nullptr)", "RESOLVED FIXED (Core::Graphics)", "same function family, different trigger"),
    ],
    repro=[
        dict(bug=1640053, verdict="not applicable",
             steps="Feature bug: implement EGL glxtest on Wayland. Nothing to reproduce.",
             observed="Our tree already has that work; our failure is inside it, so a different problem.", evidence="toolkit/xre/gfxtest/glxtest.cpp"),
        dict(bug=1751238, verdict="different bug",
             steps="Needs a UBSan build under rr on x86_64 where the extension string is null; not available here.",
             observed="Not run. Its null-check on the extension string exists in BASE; ours is a null function pointer.", evidence="code reading"),
        dict(bug="ours", verdict="reproduced earlier on device (not today)",
             steps="Run the fork build without the fix on the phone; read about:support Graphics.",
             observed="`libEGL missing methods for GL test`, WEBRENDER blocklisted FEATURE_FAILURE_GLXTEST_FAILED (gpu agent, earlier build).",
             evidence="evidence/notes-gpu.md"),
    ],
    evidence_notes=["gpu.md"],
)

chunk(
    slug="02-sandbox-mfd-huge-mask",
    title="SandboxFilter: define MFD_HUGE_MASK/SHIFT independently of MFD_HUGETLB",
    product="Core", component="Security: Process Sandboxing",
    summary="Linux build fails in SandboxFilter.cpp with old kernel headers and a new glibc: use of undeclared identifier MFD_HUGE_MASK",
    bug_type="defect", severity="S4",
    files=["security/sandbox/linux/SandboxFilter.cpp"],
    status="ready (verified on a reduced repro with the SFOS cross sysroot)", readiness="high",
    depends_on=[], snapshot=False,
    filing="New bug (nothing found on Bugzilla). Low priority; may be declined if only newer headers are supported, then keep downstream.",
    description="""\
**Problem.** `SandboxFilter.cpp` back-fills newer kernel constants:

```
#ifndef MFD_HUGETLB
#  define MFD_HUGETLB 4U
#  define MFD_HUGE_MASK MAP_HUGE_MASK
#  define MFD_HUGE_SHIFT MAP_HUGE_SHIFT
#else
static_assert(MFD_HUGE_MASK == MAP_HUGE_MASK);
...
```

It assumes `MFD_HUGETLB`, `MFD_HUGE_MASK` and `MFD_HUGE_SHIFT` come together. glibc's `<sys/mman.h>` (`bits/mman-shared.h`, guarded by
`#ifndef MFD_CLOEXEC`) defines `MFD_HUGETLB` but not `MFD_HUGE_MASK`/`MFD_HUGE_SHIFT`; those come from `<linux/memfd.h>` of kernel headers >= 4.14.
When `<sys/mman.h>` is included first (true in the unified source `Unified_cpp_sandbox_linux2.cpp`) and the kernel headers are older,
the `#else` branch is taken and the `static_assert` fails with `use of undeclared identifier 'MFD_HUGE_MASK'`.

**Fix.** Guard each group on its own macro. No behaviour change where headers are new enough.
""",
    risks="None at runtime (constants only). The `static_assert`s remain when all constants exist.",
    tested="""\
- Reduced repro compiled with the in-tree clang against the SFOS aarch64 sysroot: BASE guard fails with 3 errors, patched guard compiles (`evidence/compile.log`, `evidence/guard-repro.cpp`).
- The fork builds with `--enable-sandbox`; content sandbox level 6 is active on device (`evidence/notes-sandbox.md`).
- Not tested: desktop x86_64 (should be a no-op).
""",
    tests_wanted="Build-only change; a try push is enough.",
    reviewers="Primary r?jld; alternates r?gcp, r?#sandbox-reviewers (checked 2026-12-12)",
    related=[],
    repro=[
        dict(bug="none found", verdict="not applicable",
             steps="Searched Bugzilla (summary substrings `MFD_HUGE_MASK`, `sandbox memfd`): no related bug.", observed="-", evidence="-"),
        dict(bug="ours", verdict="reproduced (host cross toolchain, in this session)",
             steps="`clang++ --target=aarch64-linux-gnu --sysroot=sysroot/target -DUNIFIED=1 -fsyntax-only evidence/guard-repro.cpp`; add `-DGUARD_FIXED=1` for the patched guard.",
             observed="BASE guard: `use of undeclared identifier 'MFD_HUGE_MASK'` (x3); patched guard: compiles.",
             evidence="evidence/compile.log"),
    ],
    evidence_notes=["sandbox.md"],
)

chunk(
    slug="03-wayland-fullscreen-refused",
    title="GTK/Wayland: complete the fullscreen transition when the compositor never reports it",
    product="Core", component="Widget: Gtk",
    summary="[Wayland] Firefox waits forever for fullscreen when the compositor ignores xdg_toplevel.set_fullscreen",
    bug_type="defect", severity="S3",
    files=["widget/gtk/nsWindow.cpp", "widget/gtk/nsWindow.h"],
    status="comment on existing bug 1727815; do not file separately", readiness="medium",
    depends_on=[], snapshot=True,
    filing="Do NOT file new. Comment on bug 1727815 (NEW, good-first-bug) with the approach and offer the patch; the bug's latest direction is `nsWindow::IsFullscreenSupported()`.",
    description="""\
**Problem.** lipstick accepts `xdg_toplevel.set_fullscreen` but never reports the `fullscreen` state back (bug 1727815 describes the
same mechanism for compositors that refuse it). `nsWindow::MakeFullScreen()` then leaves the Gecko window in a transitional state: the
fullscreen request from content (`requestFullscreen()`, video fullscreen button) never completes.

**Fix (as shipped in the fork).** After `MakeFullScreen()` on Wayland, schedule a 300 ms delayed runnable (`nsWindow::EmulateFullscreenState`).
If GDK still has no `GDK_WINDOW_STATE_FULLSCREEN` and Gecko's size mode does not match the request, synthesise the window-state change
`OnWindowStateEvent` would have received. This is the timeout approach suggested early in 1727815 (the landed variant was backed out, assertion in `nsGlobalWindowOuter.cpp`).

**Alternative upstream route.** 1727815 comment 20: compositors that cannot fullscreen should say so and `nsWindow::IsFullscreenSupported()` should
return false. Check whether lipstick (xdg_wm_base v6) sends `xdg_toplevel.wm_capabilities` without `fullscreen`: if so that is the cleaner fix.
""",
    risks="""\
- A synthesised state could desync GDK and Gecko if the compositor honours the request later than 300 ms (the runnable checks GDK's state first).
- Arbitrary delay; an extra runnable on every Wayland fullscreen toggle.
- Older attempt tripped an assertion: run fullscreen mochitests on a debug build.
- The live tree gates this behind a pref in `nsWindowWaylandWorkarounds.cpp` (`evidence/live-snapshot.diff`); upstream will not want a pref.
""",
    tested="""\
- Fork build: fullscreen from page JS via Marionette completes (earlier sessions, no log kept). lipstick still does not enlarge the window to the panel (`evidence/notes-mobileui.md`).
- Not tested: debug build, upstream fullscreen mochitests, other compositors.
""",
    tests_wanted="`dom/base/test/fullscreen`, `browser/base/content/test/fullscreen` on Linux; a refusing-compositor test would need a mock compositor.",
    reviewers="Primary r?stransky; alternates r?emilio, r?#gtk-reviewers (checked 2026-12-12)",
    related=[
        (1727815, "[Wayland] Firefox becomes unresponsive if the wayland compositor refuses a fullscreen request", "NEW, S3, good-first-bug, unassigned", "same mechanism"),
        (2078254, "[Wayland][KDE-PIP] PiP windows cannot be moved after being double clicked", "RESOLVED FIXED", "cited in 1727815 as handled via IsFullscreenSupported"),
        (635134, "[meta] Firefox Wayland port", "NEW", "tracker"),
    ],
    repro=[
        dict(bug=1727815,
             steps="1. Run a Wayland compositor that ignores `xdg_toplevel.set_fullscreen` (Vivarium of 2021, or sway with a refusing patch). 2. Press F11 in Firefox.",
             observed="Not run: host sway/mutter fullscreen normally, no refusing compositor available, phone unreachable. Mechanism very likely the same, unverified.",
             verdict="cannot reproduce here", evidence="evidence/notes-mobileui.md ('xdg set_fullscreen accepted but no larger configure')"),
    ],
    evidence_notes=["mobileui.md"],
)

chunk(
    slug="04-wayland-popup-touch-redirect",
    title="GTK/Wayland: replay touches that land on an open popup as pointer events on the popup",
    product="Core", component="Widget: Gtk",
    summary="[Wayland][touch] Taps on open menus/panels reach the toplevel instead of the popup",
    bug_type="defect", severity="S3",
    files=["widget/gtk/nsWindow.cpp", "widget/gtk/nsWindow.h"],
    status="not verified on device; compositor-specific; file only after verification", readiness="low",
    depends_on=[], snapshot=True,
    filing="Verify on device first. Then file new, blocking 1633989, See Also 1508608/1837626. Do not comment on 1837626 (unconfirmed meta report).",
    description="""\
**Problem.** On lipstick (wl_seat v3) a touch on an open `xdg_popup` is reported to the popup's parent with parent coordinates, so Gecko
treats it as a tap on the page below: menu items cannot be tapped and the page may receive clicks under the menu.
Comparable symptoms were reported on Phosh in bug 1837626.

**Fix (as shipped).** In `nsWindow::OnTouchEvent`, for a non-popup Wayland toplevel: on `GDK_TOUCH_BEGIN` look for an open rollup widget
(`GetActiveRollupListener()->GetRollupWidget()` plus the submenu chain) whose GdkWindow contains the root coordinates. If found, replay the
sequence as synthetic `GDK_MOTION_NOTIFY` + `GDK_BUTTON_PRESS/RELEASE` (button 1) on that popup. Popups also return FALSE from `OnTouchEvent`
so GTK synthesises pointer events for touches that do reach a popup.

**Why this may not be upstreamable.** It works around compositor behaviour; a conformant compositor never sends the toplevel a touch inside a popup.
""",
    risks="""\
- Synthetic events with `send_event = TRUE`; multi-touch while a popup is open is reduced to one sequence.
- Returning FALSE from popups' `OnTouchEvent` changes touch handling on every Wayland compositor (regression risk near bug 1508608).
- The live tree gates this behind a pref (`evidence/live-snapshot.diff`).
""",
    tested="Compiles (cross build). **Not verified on device** (TODO.md); phone unreachable today.",
    tests_wanted="No way to inject Wayland touch into a popup in CI. Manual plan: tap hamburger menu, tap an item, tap outside, long-press context menu then tap an item.",
    reviewers="Primary r?stransky; alternates r?emilio, r?#gtk-reviewers (checked 2026-12-12)",
    related=[
        (1508608, "[Wayland][touch] Addon popups and context menus do not close when clicked away using touch controls", "RESOLVED FIXED in 91", "same area, different symptom"),
        (1837626, "The Linux ARM64 wayland touch menu compatibility is kind of dire and degrading very fast", "UNCONFIRMED, S3", "PinePhone/Phosh report of touch+menu bugs"),
        (1615383, "[wayland] Popups opened via touch are wrongly positioned and uncloseable", "RESOLVED DUPLICATE of 1508608", "same family"),
        (1664947, "[Wayland] Multiple popups overlaying each other with touchscreen", "RESOLVED WORKSFORME", "same family"),
        (1633989, "[Wayland] Popup issues tracker", "NEW", "tracker to block"),
    ],
    repro=[
        dict(bug=1508608,
             steps="Wayland touch session: open an add-on popup or context menu by touch, then touch outside.",
             observed="Not run (no touch Wayland desktop here; fixed upstream in 91). Different symptom from ours (taps never reach the popup).",
             verdict="different bug", evidence="bug text; TODO.md"),
        dict(bug=1837626,
             steps="PinePhone + Phosh, Firefox 102 ESR: open menus by touch; the wrong entry is often triggered.",
             observed="Not run (no Phosh device). Possibly the same class, different compositor.",
             verdict="cannot reproduce here", evidence="-"),
        dict(bug="ours", verdict="unverified",
             steps="On the phone: tap the app menu, tap an item, with `MOZ_LOG=nsWindow:5`.",
             observed="Not run (phone unreachable).", evidence="TODO.md"),
    ],
    evidence_notes=["focus-touch.md"],
)

chunk(
    slug="05-wayland-popup-focus-transfer",
    title="GTK/Wayland: do not roll up menus when keyboard focus moves from the toplevel to a popup",
    product="Core", component="Widget: Gtk",
    summary="[Wayland] Touching a menu closes it before the tap arrives, because focus moves to the popup and the toplevel gets focus-out",
    bug_type="defect", severity="S3",
    files=["widget/gtk/nsWindow.cpp"],
    status="not verified on device; sibling of chunk 04", readiness="low",
    depends_on=["04-wayland-popup-touch-redirect"], snapshot=True,
    filing="File together with 04 as a second patch of the same bug, after verification.",
    description="""\
**Problem.** lipstick moves keyboard focus to a popup as soon as it is touched. `nsWindow::OnContainerFocusOutEvent` then calls
`RollupAllMenus()` for the toplevel's focus-out, closing the menu before the tap is delivered.

**Fix (as shipped).** Skip `RollupAllMenus()` on Wayland when an open rollup widget exists (`popupHasFocus`). The live tree has a more precise
version (`RollupMenusUnlessPopupFocused`: wait 100 ms, then roll up only if neither the toplevel nor an open popup has focus), behind a pref.

**Caveat.** The shipped version suppresses the rollup whenever any popup is open, so a real focus loss no longer closes menus; propose the delayed version.
""",
    risks="Menus may stay open on real focus loss (simple version); 100 ms latency (delayed version). Interacts with 1508608's rollup-on-touch logic.",
    tested="Compiled only; not verified on device.",
    tests_wanted="Manual only (compositor behaviour).",
    reviewers="Primary r?stransky; alternates r?emilio, r?#gtk-reviewers (checked 2026-12-12)",
    related=[
        (1508608, "[Wayland][touch] Addon popups and context menus do not close when clicked away using touch controls", "RESOLVED FIXED", "opposite direction"),
        (1633989, "[Wayland] Popup issues tracker", "NEW", "tracker"),
    ],
    repro=[
        dict(bug=1508608, verdict="different bug", steps="See chunk 04.", observed="About closing menus; ours about closing them too early.", evidence="-"),
        dict(bug="ours", verdict="unverified", steps="On the phone tap a menu item with `MOZ_LOG=nsWindow:5`; look for `OnContainerFocusOutEvent` before activation.", observed="Phone unreachable.", evidence="-"),
    ],
    evidence_notes=[],
)

chunk(
    slug="06-wayland-constrain-popups-to-window",
    title="layout: optionally constrain all Wayland popups to the window area",
    product="Core", component="XUL",
    summary="[Wayland] Popups can extend off-screen when the compositor does not apply xdg_positioner constraint adjustment",
    bug_type="defect", severity="S3",
    files=["layout/xul/nsMenuPopupFrame.cpp", "modules/libpref/init/StaticPrefList.yaml"],
    status="need not established on lipstick; reframe or drop", readiness="medium",
    depends_on=[], snapshot=True,
    filing="Only if a failing case is found. Then new bug in Widget: Gtk, See Also 1941237, blocking 1633989.",
    description="""\
**Problem.** Bug 1941237 (fixed in 142) makes Wayland tooltips always constrain to the window area in layout. `nsMenuPopupFrame::GetConstraintRect`
leaves other popups to the compositor's `xdg_positioner` constraint adjustment. A compositor not applying it would let menus extend beyond a narrow window.
Per notes/mobileui.md lipstick *does* honour it, so the need is not established.

**Fix.** In the Wayland branch of `GetConstraintRect`, also constrain all popups to the window rect when pref
`widget.wayland.constrain-popups-to-window` is true (default false).
""",
    risks="Changes popup placement for every Wayland user if enabled by default; possible double adjustment with the compositor.",
    tested="Compiles. At 361 CSS px popups fit without the pref (`evidence/notes-mobileui.md`); the pref path is untested.",
    tests_wanted="`layout/xul/test` popup position tests with a small Wayland window.",
    reviewers="Primary r?emilio; alternates r?stransky, r?#layout-reviewers (checked 2026-12-12)",
    related=[
        (1941237, "[wayland] Tooltips not constrained to screen if another popup is open", "VERIFIED FIXED in 142", "precedent for tooltips only"),
        (1974632, "Tooltips outside of screen when menu is open", "RESOLVED DUPLICATE of 1941237", "same"),
        (1633989, "[Wayland] Popup issues tracker", "NEW", "tracker"),
    ],
    repro=[
        dict(bug=1941237,
             steps="Hover the hamburger button (tooltip is moved inside the screen); open the menu and hover again: tooltip outside the screen.",
             observed="Not run: fixed in 142, our tree (164) contains the fix, no Wayland desktop session used here. Our case (non-tooltip popups) is different.",
             verdict="different bug", evidence="bug 1941237"),
        dict(bug="ours", verdict="cannot reproduce here (no known failing case)",
             steps="Open the app menu and context menus at 361 CSS px.", observed="All fit with the compositor's adjustment (notes/mobileui.md).", evidence="evidence/notes-mobileui.md"),
    ],
    evidence_notes=["mobileui.md"],
)

chunk(
    slug="07-apz-longtap-contextmenu-pref",
    title="APZ: pref to suppress the contextmenu event on long tap",
    product="Core", component="Panning and Zooming",
    summary="Allow long tap to select text without opening a context menu (pref apz.longtap_contextmenu.enabled)",
    bug_type="enhancement", severity="S4",
    files=["gfx/layers/apz/util/APZEventState.cpp", "modules/libpref/init/StaticPrefList.yaml"],
    status="needs design discussion; likely stays downstream", readiness="low",
    depends_on=[], snapshot=False,
    filing="Do not file yet. If filed: new enhancement bug.",
    description="""\
**Problem.** On Sailfish OS taps are often treated as long presses (TODO.md; cause unverified) and every long tap dispatches `contextmenu`, which opens
the desktop context menu in the middle of normal browsing.

**Fix (as shipped).** `APZEventState::FireContextmenuEvents` dispatches the synthesized `contextmenu` only when `apz.longtap_contextmenu.enabled`
(default true = no change). `eMouseLongTap` (selection) is still sent.

**Assessment.** This disables standard web-platform behaviour; upstream will want a product/spec-driven design rather than an APZ pref. Probably downstream.
""",
    risks="Pages and UI lose the context menu on touch when disabled; bookkeeping after the skipped dispatch may need care.",
    tested="Compiles (cross). Behaviour with the pref off not verified on device.",
    tests_wanted="`gfx/layers/apz/test/mochitest` long-tap tests with the pref flipped.",
    reviewers="Primary r?hiro; alternates r?botond, r?#apz-reviewers (checked 2026-12-12)",
    related=[
        (1902949, "Event.buttons by contextmenu is different of Chrome when using long tap", "RESOLVED FIXED in 131", "same function, different concern"),
    ],
    repro=[
        dict(bug=1902949,
             steps="GeckoView or Windows tablet: long-tap an element listening for `contextmenu`, log `event.buttons`.",
             observed="Not run: Android/Windows only, fixed in 131; ours (suppressing the event) is unrelated.", verdict="different bug", evidence="bug 1902949"),
        dict(bug="ours", verdict="unverified", steps="On phone with `MOZ_LOG=apz.gesture:5`, check whether short taps become LongTap.", observed="Phone unreachable.", evidence="TODO.md"),
    ],
    evidence_notes=[],
)

chunk(
    slug="08-viewport-internal-pages",
    title="Document::GetViewportInfo: ignore meta viewport in chrome, about: and moz-extension: documents",
    product="Core", component="DOM: Core & HTML",
    summary="With dom.meta-viewport.enabled on desktop, about: pages and chrome documents get a 980px viewport instead of the window width",
    bug_type="defect", severity="S4",
    files=["dom/base/Document.cpp"],
    status="depends on narrow-window motivation (tracker 1579348)", readiness="medium",
    depends_on=[], snapshot=False,
    filing="New bug, See Also 1579348. Keep to the desktop touch/tablet use case with `dom.meta-viewport.enabled`.",
    description="""\
**Problem.** With `dom.meta-viewport.enabled=true` on a non-Android build, documents without a viewport meta tag get the 980px default viewport,
including chrome documents, `about:` pages and extension pages. At 361 CSS px `about:preferences`, `about:addons` and `about:config` laid out at 980px and were scaled down.

**Fix.** In the `ignoreMetaTag` lambda of `Document::GetViewportInfo` (non-Android): treat chrome docs, `IsAboutPage()` and `moz-extension:` documents
like fullscreen ones (bug 1696717) and ignore the meta viewport. `patch.diff` is the ungated form; the live tree gates it by `dom.meta-viewport.ignore-in-internal-pages` (default false), which upstream may prefer to avoid.
""",
    risks="Extension pages relying on a meta viewport lose it when the pref is on; no change when `dom.meta-viewport.enabled` is false.",
    tested="Fork device (headless Marionette, 361px): those pages lay out at 361 CSS px after the change, 980 before (`evidence/notes-mobileui.md`). Not tested: pinch zoom, extension pages.",
    tests_wanted="A `layout/base/tests/mobile_viewport`-style test: with the pref on, `about:buildconfig` has `innerWidth` equal to the browser width.",
    reviewers="Primary r?botond; alternates r?emilio, r?#dom-reviewers (checked 2026-12-12)",
    related=[
        (1579348, "[meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker", "UNCONFIRMED (meta, Core::Graphics)", "tracker"),
        (1579392, "[meta] improve experience for mobile touch screens", "RESOLVED INACTIVE (Firefox::General)", "older tracker"),
        (1696717, "Bad interaction between fullscreen and viewport scaling", "RESOLVED FIXED", "precedent: meta viewport ignored in fullscreen"),
    ],
    repro=[
        dict(bug=1579348, verdict="not applicable", steps="Tracker; no steps.", observed="-", evidence="-"),
        dict(bug="ours", verdict="reproduced earlier on device (not today)",
             steps="Phone, `dom.meta-viewport.enabled=true`, 361px window, open `about:preferences`.", observed="980px before, 361px after.", evidence="evidence/notes-mobileui.md"),
    ],
    evidence_notes=["mobileui.md"],
)


def about(slug, title, product, component, summary, files, description, tested, related_extra, reviewers, notes, repro_ours, extra_risk="", readiness="medium", status="ready after screenshots; CSS-only"):
    chunk(
        slug=slug, title=title, product=product, component=component, summary=summary,
        bug_type="enhancement", severity="S4", files=files, status=status, readiness=readiness,
        depends_on=[], snapshot=True,
        filing="File one bug per page, See Also 1579348. Attach before/after screenshots at 361 CSS px.",
        description=description,
        risks="- CSS only; widths above the breakpoint are unaffected.\n" + extra_risk,
        tested=tested,
        tests_wanted="No upstream tests for narrow layouts; offer before/after screenshots at 361 and 480 CSS px.",
        reviewers=reviewers,
        related=[
            (1579348, "[meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker", "UNCONFIRMED (meta)", "tracker for narrow/phone layouts"),
            (1579392, "[meta] improve experience for mobile touch screens", "RESOLVED INACTIVE", "older tracker"),
        ] + related_extra,
        repro=[dict(bug=1579348, verdict="not applicable", steps="Tracker.", observed="-", evidence="-")] + repro_ours,
        evidence_notes=notes,
    )


about(
    "09-about-preferences-narrow", "about:preferences: tighter margins at <=480px",
    "Firefox", "Settings", "about:preferences wastes horizontal space at 480px and narrower windows",
    ["browser/themes/shared/preferences/preferences.css"],
    """\
**Problem.** At <=480 CSS px the `moz-page-nav` start margin and main content padding keep desktop values, leaving a 254px content column at 361 CSS px.

**Fix.** `@media (max-width: 480px)` rules: smaller `--page-nav-margin-inline-start` for `#categories` and `padding-inline: var(--space-small)` for `.main-content`. Column grows 254 -> 298px.
""",
    "Fork device, headless Marionette at 361px (`evidence/notes-fenix-aboutpages.md`): no horizontal overflow on several categories. Not tested: RTL, high zoom.",
    [], "(Settings reviewers; verify with find-reviewer)", ["fenix-aboutpages.md"],
    [dict(bug="ours", verdict="reproduced earlier on device (not today)", steps="361px window, open about:preferences.", observed="254px column before, 298px after.", evidence="evidence/notes-fenix-aboutpages.md")],
)

about(
    "10-about-addons-narrow", "about:addons: narrower sidebar and margins at <=480px",
    "Toolkit", "Add-ons Manager", "about:addons sidebar takes too much width at 480px and narrower",
    ["toolkit/mozapps/extensions/content/aboutaddons.css"],
    """\
**Problem.** The existing `max-width: 480px` block keeps a 72px sidebar and desktop margins, leaving ~274px for the list at 361 CSS px.

**Fix.** `--sidebar-width: 48px`, small main margins and a smaller `moz-page-nav` margin at <=480px. The committed fork patch (0005) edits `aboutaddons.css` in place;
the live tree moved it to `aboutaddons-phone.css` (needs `jar.mn` + `<link>`), which upstream would not want: file the in-place variant.
""",
    "Fork device, headless 361px: #main 274 -> 298px, no overflow (`evidence/notes-fenix-aboutpages.md`). Not tested: long add-on names.",
    [(1660674, "Make search bar a button when width is smaller in add-ons manager", "RESOLVED WONTFIX", "upstream declined narrow-width work outside a redesign")],
    "(Add-ons Manager reviewers; verify)", ["fenix-aboutpages.md"],
    [dict(bug=1660674, verdict="different bug", steps="Narrow about:addons: search bar should collapse to a button.", observed="Not run; our change does not touch the search bar. Closed WONTFIX: expect pushback on redesign, a small margin tweak may be fine.", evidence="bug 1660674"),
     dict(bug="ours", verdict="reproduced earlier on device (not today)", steps="361px window, about:addons.", observed="Sidebar 72px, #main 274px before; 48px / 298px after.", evidence="evidence/notes-fenix-aboutpages.md")],
)

about(
    "11-about-logins-narrow", "about:logins: single-column layout and wrapping header at <=480px",
    "Firefox", "about:logins", "about:logins list and details do not fit side by side at 480px and narrower",
    ["browser/components/aboutlogins/content/aboutLogins.css", "browser/components/aboutlogins/content/components/login-item.css"],
    """\
**Problem.** about:logins uses a two-column grid; at 361 CSS px the Edit/Remove buttons of the detail pane are clipped.

**Fix.** Single-column grid (header / list 40% / detail) and wrapping header/padding in `login-item` at <=480px. Shipped in 0006 as in-place edits; the live tree moved the rules to `*-phone.css`.
""",
    "Fork device, headless 361px with a throwaway login: no overflow; list and detail stack. Not done: back navigation from detail to list when stacked.",
    [], "(about:logins reviewers; verify)", ["fenix-aboutpages.md"],
    [dict(bug="ours", verdict="reproduced earlier on device (not today)", steps="361px window, about:logins with one login.", observed="Edit/Remove clipped before; fits after.", evidence="evidence/notes-fenix-aboutpages.md")],
    extra_risk="- Stacked layout has no back navigation, which a design review would want first.\n",
    readiness="low", status="needs a back-navigation story before filing",
)

about(
    "12-newtab-narrow-grid", "New Tab (nova grid): single column and 4-column top sites below the small breakpoint",
    "Firefox", "New Tab Page", "New Tab page overflows horizontally at 361 CSS px (three-column nova grid)",
    ["browser/extensions/newtab/content-src/components/Base/_Grid.scss", "browser/extensions/newtab/content-src/styles/nova/_TopSites.scss"],
    """\
**Problem.** The nova grid (two 148px sidebars + >=334px content) cannot fit in 361 CSS px: `scrollWidth` 679 vs 361.

**Fix.** Below `$break-point-small` stack sidebars and content and use a 4-column top-sites grid.
**Note:** newtab ships a prebuilt bundle generated from these SCSS files; the patch changes sources only. Rebuild the bundle per newtab's docs before submitting.
""",
    "Not re-verified in this session; the front-end agent is refactoring this concurrently, so the snapshot may be stale.",
    [], "(New Tab Page team; verify)", ["fenix-home.md"],
    [dict(bug="ours", verdict="reproduced earlier on device (not today)", steps="361px window, about:home with nova.", observed="scrollWidth 679 vs innerWidth 361.", evidence="evidence/notes-fenix-home.md")],
    extra_risk="- Generated bundles must be rebuilt; product team may own the design.\n", readiness="low",
    status="front-end in flux; verify against current newtab before filing",
)

about(
    "13-reader-controls-narrow", "about:reader: clamp control panels and pre blocks to the viewport",
    "Toolkit", "Reader Mode", "Reader view text and colour controls are wider than the viewport on narrow windows",
    ["toolkit/themes/shared/aboutReader.css"],
    """\
**Problem.** `#text-layout-controls` is a fixed 340px and `#color-controls` 400px wide, wider than a 361 CSS px viewport; long `pre` lines are clipped.

**Fix.** `width: min(340px, calc(100vw - 100px))`, `width: min(400px, calc(100vw - 64px))`, and `overflow-x: auto` on `.moz-reader-content pre`.
""",
    "Not verified in this session; needs before/after screenshots.",
    [], "(Reader Mode reviewers; verify)", [],
    [dict(bug="ours", verdict="unverified", steps="Open a readerable page at 361px, open the text/colour controls.", observed="Not run.", evidence="-")],
    readiness="medium", status="needs screenshots",
)

chunk(
    slug="14-wayland-compositor-v3-damage",
    title="GTK/Wayland: accept wl_compositor v3 and fall back to wl_surface_damage",
    product="Core", component="Widget: Gtk",
    summary="Firefox does not start on Wayland compositors that only offer wl_compositor v3",
    bug_type="enhancement", severity="S4",
    files=["widget/gtk/WaylandSurface.cpp", "widget/gtk/nsWaylandDisplay.cpp"],
    status="downstream by default: probably declined upstream (bug 1644312)", readiness="low",
    depends_on=[], snapshot=False,
    filing="Do not file. At most a comment on 1644312 (WONTFIX) noting a v3 fallback patch exists; it was declined because `wl_surface_damage_buffer` needs v4.",
    description="""\
**Why probably not.** Bug 1644312 declined v3 support: v4 is needed for `wl_surface_damage_buffer()`. Few current compositors are v3; only legacy Qt compositors (lipstick) need it.

**What the fork does.** `nsWaylandDisplay` binds `wl_compositor` at `MIN(version, 4)` instead of skipping it when version < 4; `WaylandSurface` uses `wl_surface_damage()` (whole surface) when the bound version is < 4.

**Risks upstream would raise.** Whole-surface damage is wasteful; more code paths to test.
""",
    risks="Damage precision on v3; other v4-only requests in widget/gtk are not covered.",
    tested="Fork runs on lipstick (v3) with this. Not tested on other v3 compositors.",
    tests_wanted="n/a", reviewers="stransky",
    related=[(1644312, "[KDE] Firefox won't launch with Wayland v.3 wl_compositor", "RESOLVED WONTFIX", "same root cause")],
    repro=[
        dict(bug=1644312,
             steps="Run Firefox under a Wayland compositor advertising `wl_compositor` v3; observe a protocol error / failure to start.",
             observed="Not run on device (phone unreachable). By code reading of BASE `nsWaylandDisplay` the compositor is only bound for version >= 4, the same family. No v3 compositor on the host.",
             verdict="same bug (by code reading; not reproduced)", evidence="widget/gtk/nsWaylandDisplay.cpp"),
    ],
    evidence_notes=[],
)

chunk(
    slug="15-wayland-seat-single-device-resource",
    title="GTK/Wayland: do not create a second wl_pointer/wl_touch on wl_seat < v4; fetch the keymap and release",
    product="Core", component="Widget: Gtk",
    summary="Input never reaches GDK on compositors that deliver input only to the newest wl_pointer/wl_keyboard/wl_touch resource",
    bug_type="defect", severity="S3",
    files=["widget/gtk/nsWaylandDisplay.cpp", "widget/gtk/nsWaylandDisplay.h"],
    status="downstream; compositor bug workaround", readiness="low",
    depends_on=[], snapshot=True,
    filing="Do not file now.",
    description="""\
**Problem.** `nsWaylandDisplay` binds its own `wl_seat` and creates `wl_pointer`, `wl_keyboard`, `wl_touch` next to GDK's. lipstick (wl_seat v3)
sends input to the newest resource of a client, which is Firefox's with no-op listeners: `wl_keyboard.enter` never reached GDK (no focus-in, IME unusable) and touch never reached GDK.

**Fix.** For `wl_seat` < v4 skip pointer/touch and, after fetching the keymap once (needed by `KeymapWrapper`), `wl_keyboard_release()` it.

**Why probably not upstream.** Spec-compliant compositors deliver to every bound resource; this works around a compositor bug using a version heuristic.
""",
    risks="Anything relying on Firefox's own pointer/touch listeners is disabled on seat < 4; keymap fetched once.",
    tested="On device: wl.log showed `wl_keyboard.release()`, then GDK focus-in and `OnTouchEvent` for real taps (`evidence/notes-focus-touch.md`). Content-level touch not verified.",
    tests_wanted="n/a", reviewers="stransky",
    related=[(1633989, "[Wayland] Popup issues tracker", "NEW", "loosely related tracker")],
    repro=[
        dict(bug="none found", verdict="not applicable", steps="Searched Bugzilla for `wl_seat`, `libhybris`, `Sailfish`: only unrelated old bugs.", observed="-", evidence="-"),
        dict(bug="ours", verdict="reproduced earlier on device (not today)", steps="Phone, WAYLAND_DEBUG=1: compare which wl_keyboard/wl_touch id receives `enter`/`down`.", observed="Before: Firefox's resource got events, GDK's none; after: GDK's did.", evidence="evidence/notes-focus-touch.md"),
    ],
    evidence_notes=["focus-touch.md"],
)

chunk(
    slug="16-hybris-tls-guard",
    title="nsBrowserApp: zero thread_local placeholder so libhybris' __tls_get_addr does not crash",
    product="Firefox", component="General",
    summary="(downstream) crash in libhybris linker when the executable has static TLS at TPIDR_EL0+0x10",
    bug_type="defect", severity="S4",
    files=["browser/app/nsBrowserApp.cpp"],
    status="downstream only; not for filing", readiness="n/a",
    depends_on=[], snapshot=False,
    filing="Do not file. Workaround for a libhybris linker bug; better fixed in libhybris.",
    description="""\
**What.** On aarch64 glibc the first static TLS slot of the executable lives at TPIDR_EL0+0x10. libhybris' Android linker (its `__tls_get_addr`) reads that word as a
pointer and crashes when it is non-zero. Once glxtest passes (chunk 01) the parent crashes in `eglInitialize` on the renderer thread (fault address equals a thread id from the first TLS variable).
The fork declares `thread_local uintptr_t gHybrisTlsGuard = 0` in `nsBrowserApp.cpp` so it takes slot 0.

**Assessment.** Fragile (depends on TLS layout order) and a libhybris bug. Keep downstream.
""",
    risks="Relies on being the first TLS variable; new TLS before it breaks it silently.",
    tested="Device: hardware WebRender works with the guard (`evidence/notes-gpu.md`). Not tested without.",
    tests_wanted="n/a", reviewers="n/a", related=[],
    repro=[dict(bug="none found", verdict="not applicable", steps="Searched Bugzilla for `libhybris`: nothing relevant.", observed="-", evidence="-"),
           dict(bug="ours", verdict="reproduced earlier on device (not today)", steps="Fork build with chunk 01 but without the guard, EGL init.", observed="SIGSEGV in the hybris linker on the Renderer thread (notes/gpu.md).", evidence="evidence/notes-gpu.md")],
    evidence_notes=["gpu.md"],
)

chunk(
    slug="17-phone-layout-design-note",
    title="Phone layout (browser.window.phone-layout): design note",
    product="Firefox", component="Theme",
    summary="(not for filing) Fork-only phone UI: bottom toolbar, trimmed menu, narrow panels",
    bug_type="enhancement", severity="S4",
    files=["patches/firefox/0004-phone-layout-ui.patch", "patches/firefox/0006-fenix-style-ui.patch (UI parts)"],
    status="downstream design; not for filing", readiness="n/a",
    depends_on=[], snapshot=False, no_patch=True,
    filing="Do not file. Reusable generic pieces were split into chunks 07-13.",
    description="""\
**Scope.** Pref `browser.window.phone-layout` (false in `firefox.js`, true in `rpm/sfos.js`) switches desktop Firefox to a phone layout: zero window min width,
hidden tab strip with buttons in the nav bar, hidden window buttons, nav bar anchored at the bottom, full-width bottom-sheet panels.

**Where.** `patches/firefox/0004` and `0006`; the live tree is being restructured into `PhoneLayout.sys.mjs` + `phone-layout.css`.

**Upstream stance.** Bug 1579348 discussion: desktop UI is not designed for phones; a design effort is needed first. Nothing to file.
""",
    risks="n/a", tested="See notes/mobileui.md, notes/fenix-toolbar.md.", tests_wanted="n/a", reviewers="n/a",
    related=[
        (1579348, "[meta] Firefox for Librem 5, PinePhone & other Linux phones support tracker", "UNCONFIRMED (meta)", "where the discussion lives"),
        (1660674, "Make search bar a button when width is smaller in add-ons manager", "RESOLVED WONTFIX", "indicates upstream stance"),
    ],
    repro=[dict(bug=1579348, verdict="not applicable", steps="Tracker.", observed="-", evidence="-"),
           dict(bug=1660674, verdict="not applicable", steps="Narrow add-ons search bar.", observed="Not run; WONTFIX.", evidence="-")],
    evidence_notes=["mobileui.md", "fenix-toolbar.md"],
)
