#!/usr/bin/env python3
"""Generate ext/<chunk>/ files and ext/INDEX.md from chunks.py.

Usage: python3 ext/tools/gen.py   (run from anywhere)
Patches come from the committed fork patches (BASE-applicable) and are
validated with `git apply --cached --check` against a scratch index.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.dirname(HERE)
REPO = os.path.dirname(EXT)
FX = os.path.join(os.path.dirname(REPO), "firefox")
PATCHES = os.path.join(REPO, "patches", "firefox")
NOTES = os.path.join(REPO, "notes")
BASE = open(os.path.join(PATCHES, "BASE")).read().split()[0]

sys.path.insert(0, HERE)
from chunks import C, ENV, BEFORE_FILING  # noqa: E402

BUGZILLA = "https://bugzilla.mozilla.org"


def parse_patch(name):
    """Return {path: (header_lines, [hunk_lines...])}."""
    files = {}
    cur = None
    for line in open(os.path.join(PATCHES, name)).read().split("\n"):
        m = re.match(r"diff --git a/(\S+) b/", line)
        if m:
            cur = files.setdefault(m.group(1), ([], []))
            cur[0].append(line)
            continue
        if cur is None:
            continue
        if line.startswith("@@"):
            cur[1].append([line])
        elif cur[1]:
            cur[1][-1].append(line)
        else:
            cur[0].append(line)
    for path, (hdr, hunks) in files.items():
        for h in hunks:
            while h and h[-1] == "":
                h.pop()
    return files


def emit(selections):
    """selections: list of (path, header, [hunks]) -> patch text, renumbered."""
    out = []
    for path, header, hunks in selections:
        out.extend(header)
        delta = 0
        for h in hunks:
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)", h[0])
            old, oldn, _new, newn, rest = m.groups()
            old = int(old)
            new = old + delta
            oldn = int(oldn) if oldn is not None else 1
            newn = int(newn) if newn is not None else 1
            delta += newn - oldn
            out.append(f"@@ -{old},{oldn} +{new},{newn} @@{rest}")
            out.extend(h[1:])
    return "\n".join(out) + "\n"


def pick(patch, path, regex=None):
    files = PARSED[patch]
    hdr, hunks = files[path]
    if regex:
        hunks = [h for h in hunks if re.search(regex, "\n".join(h))]
        assert hunks, (patch, path, regex)
    return (path, hdr, hunks)


PARSED = {n: parse_patch(n) for n in sorted(os.listdir(PATCHES)) if n.endswith(".patch")}
P1, P2, P3, P5, P6 = [next(n for n in PARSED if n.startswith(p)) for p in ("0001", "0002", "0003", "0005", "0006")]

NSWINDOW_H = (P2, "widget/gtk/nsWindow.h")


def hand_header(path, hdr, hunk_lines):
    return (path, hdr, [hunk_lines])


def h_hunk(start, n, adds):
    """Build a one-addition hunk for nsWindow.h. adds: (before_ctx, add, after_ctx)."""
    before, add, after = adds
    lines = ["@@ -%d,%d +%d,%d @@ class nsWindow : public nsIWidget {" % (start, n, start, n + 1)]
    lines += [" " + x for x in before] + ["+" + add] + [" " + x for x in after]
    return lines


NSH_HDR = PARSED[P2]["widget/gtk/nsWindow.h"][0]
H_EMU = h_hunk(330, 6, (["", "  void OnVisibilityNotifyEvent(GdkVisibilityState aState);",
                         "  void OnWindowStateEvent(GtkWidget* aWidget, GdkEventWindowState* aEvent);"],
                        "  void EmulateFullscreenState(bool aFullScreen);",
                        ["  gboolean OnPropertyNotifyEvent(GtkWidget* aWidget, GdkEventProperty* aEvent);",
                         "  gboolean OnTouchEvent(GdkEventTouch* aEvent);",
                         "  gboolean OnTouchpadPinchEvent(GdkEventTouchpadPinch* aEvent);"]))
H_TOUCH = h_hunk(332, 6, (["  void OnWindowStateEvent(GtkWidget* aWidget, GdkEventWindowState* aEvent);",
                           "  gboolean OnPropertyNotifyEvent(GtkWidget* aWidget, GdkEventProperty* aEvent);",
                           "  gboolean OnTouchEvent(GdkEventTouch* aEvent);"],
                          "  bool RedirectTouchToPopup(GdkEventTouch* aEvent);",
                          ["  gboolean OnTouchpadPinchEvent(GdkEventTouchpadPinch* aEvent);",
                           "  void OnTouchpadHoldEvent(GdkTouchpadGesturePhase aPhase, guint aTime,",
                           "                           uint32_t aFingers);"]))

SEL = {
    "01-glxtest-egl-optional-functions": lambda: [pick(P3, "toolkit/xre/gfxtest/glxtest.cpp")],
    "02-sandbox-mfd-huge-mask": lambda: [pick(P3, "security/sandbox/linux/SandboxFilter.cpp")],
    "03-wayland-fullscreen-refused": lambda: [
        pick(P2, "widget/gtk/nsWindow.cpp", r"EmulateFullscreenState"),
        ("widget/gtk/nsWindow.h", NSH_HDR, [H_EMU])],
    "04-wayland-popup-touch-redirect": lambda: [
        pick(P2, "widget/gtk/nsWindow.cpp", r"RedirectTouchToPopup|Popups have no APZ"),
        ("widget/gtk/nsWindow.h", NSH_HDR, [H_TOUCH])],
    "05-wayland-popup-focus-transfer": lambda: [pick(P2, "widget/gtk/nsWindow.cpp", r"popupHasFocus")],
    "06-wayland-constrain-popups-to-window": lambda: [
        pick(P6, "layout/xul/nsMenuPopupFrame.cpp"),
        pick(P6, "modules/libpref/init/StaticPrefList.yaml", r"widget\.wayland\.constrain-popups")],
    "07-apz-longtap-contextmenu-pref": lambda: [
        pick(P6, "gfx/layers/apz/util/APZEventState.cpp"),
        pick(P6, "modules/libpref/init/StaticPrefList.yaml", r"apz\.longtap_contextmenu")],
    "08-viewport-internal-pages": lambda: [pick(P5, "dom/base/Document.cpp")],
    "09-about-preferences-narrow": lambda: [pick(P6, "browser/themes/shared/preferences/preferences.css")],
    "10-about-addons-narrow": lambda: [pick(P5, "toolkit/mozapps/extensions/content/aboutaddons.css")],
    "11-about-logins-narrow": lambda: [pick(P6, "browser/components/aboutlogins/content/aboutLogins.css"),
                                       pick(P6, "browser/components/aboutlogins/content/components/login-item.css")],
    "12-newtab-narrow-grid": lambda: [pick(P6, "browser/extensions/newtab/content-src/components/Base/_Grid.scss"),
                                      pick(P6, "browser/extensions/newtab/content-src/styles/nova/_TopSites.scss")],
    "13-reader-controls-narrow": lambda: [pick(P6, "toolkit/themes/shared/aboutReader.css")],
    "14-wayland-compositor-v3-damage": lambda: [
        pick(P1, "widget/gtk/WaylandSurface.cpp"),
        pick(P1, "widget/gtk/nsWaylandDisplay.cpp", r"global_registry_handler")],
    "15-wayland-seat-single-device-resource": lambda: [
        ("widget/gtk/nsWaylandDisplay.cpp", PARSED[P1]["widget/gtk/nsWaylandDisplay.cpp"][0],
         [h for h in PARSED[P1]["widget/gtk/nsWaylandDisplay.cpp"][1] if "global_registry_handler" not in "\n".join(h)]),
        pick(P1, "widget/gtk/nsWaylandDisplay.h")],
    "16-hybris-tls-guard": lambda: [pick(P3, "browser/app/nsBrowserApp.cpp")],
}

# Files whose live (newer) version differs and is shipped as evidence/live-snapshot.diff.
LIVE = {
    "03-wayland-fullscreen-refused": ["widget/gtk"],
    "04-wayland-popup-touch-redirect": ["widget/gtk"],
    "05-wayland-popup-focus-transfer": ["widget/gtk"],
    "15-wayland-seat-single-device-resource": ["widget/gtk"],
}

ORDER = [
    ("01-glxtest-egl-optional-functions", 1, "File new"),
    ("02-sandbox-mfd-huge-mask", 1, "File new (low priority)"),
    ("03-wayland-fullscreen-refused", 2, "Comment on bug 1727815"),
    ("08-viewport-internal-pages", 2, "File new"),
    ("09-about-preferences-narrow", 3, "File new (after screenshots)"),
    ("10-about-addons-narrow", 3, "File new (after screenshots)"),
    ("13-reader-controls-narrow", 3, "File new (after screenshots)"),
    ("04-wayland-popup-touch-redirect", 4, "Verify on device, then file new"),
    ("05-wayland-popup-focus-transfer", 4, "Same bug as 04 (second patch)"),
    ("06-wayland-constrain-popups-to-window", 4, "Only if a failing case is found"),
    ("11-about-logins-narrow", 5, "File new after back-navigation design"),
    ("12-newtab-narrow-grid", 5, "Check with newtab team first"),
    ("07-apz-longtap-contextmenu-pref", 6, "Hold: design discussion"),
    ("14-wayland-compositor-v3-damage", 7, "Hold: downstream (1644312 WONTFIX)"),
    ("15-wayland-seat-single-device-resource", 7, "Hold: downstream"),
    ("16-hybris-tls-guard", 7, "Never: libhybris bug"),
    ("17-phone-layout-design-note", 7, "Never: design note"),
]


def git(*args, env=None, check=True, cwd=FX):
    r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    if check and r.returncode:
        raise RuntimeError(f"git {args}: {r.stderr}")
    return r


def live_diff(paths):
    out = git("diff", BASE, "--", *paths).stdout
    for p in paths:
        r = git("ls-files", "--others", "--exclude-standard", "--", p)
        for f in r.stdout.split():
            out += git("diff", "--no-index", "/dev/null", f, check=False).stdout
    return out


def table_bugs(c):
    if not c["related"]:
        return "None found (searched Bugzilla; see Reproduction section).\n"
    rows = ["| Bug | Title | Status (checked via Bugzilla) | Relation |", "|---|---|---|---|"]
    for n, t, s, r in c["related"]:
        rows.append(f"| [{n}]({BUGZILLA}/show_bug.cgi?id={n}) | {t} | {s} | {r} |")
    return "\n".join(rows) + "\n"


def repro_md(c):
    out = []
    for r in c["repro"]:
        b = r["bug"]
        head = f"Bug {b}" if isinstance(b, int) else ("Our own failure" if b == "ours" else f"Bug search: {b}")
        out.append(f"### {head}\n- Steps: {r['steps']}\n- Observed: {r['observed']}\n- Verdict: **{r['verdict']}**\n- Evidence: {r['evidence']}\n")
    return "\n".join(out)


def enter_bug_url(c):
    text = c["description"].strip() + "\n\nEnvironment:\n" + ENV
    text = text[:3500]
    q = {"product": c["product"], "component": c["component"], "bug_type": c["bug_type"],
         "short_desc": c["summary"], "comment": text}
    ids = [str(n) for n, *_ in c["related"] if isinstance(n, int)]
    if ids:
        q["see_also"] = ",".join(f"{BUGZILLA}/show_bug.cgi?id={i}" for i in ids)
    return BUGZILLA + "/enter_bug.cgi?" + urllib.parse.urlencode(q)


def readme(c):
    deps = ", ".join(c["depends_on"]) or "none"
    patch = ("`patch.diff` is a minimal diff against BASE" + (" (**snapshot**: the live tree is being refactored)" if c["snapshot"] else "")
             if not c["no_patch"] else "No patch (design note).")
    live = ("\n`evidence/live-snapshot.diff` is the newer, pref-gated form of the same code from the live tree (including the new untracked file).\n"
            if c["slug"] in LIVE else "")
    return f"""# {c['title']}

- **Suggested Product::Component:** {c['product']} :: {c['component']} (derive/confirm with `./mach file-info bugzilla-component {c['files'][0].split(' ')[0]}`)
- **Summary (bug title):** {c['summary']}
- **Type / severity guess:** {c['bug_type']} / {c['severity']}
- **Status:** {c['status']}  (readiness: {c['readiness']})
- **Depends on:** {deps}
- **Filing advice:** {c['filing']}
- **Files:** {', '.join('`'+f+'`' for f in c['files'])}
- {patch}{live}

## Description

{c['description'].strip()}

## Environment / repro steps

{ENV}
Steps: build/run the fork on the device and perform the action in the Problem section. Expected: the normal desktop-Firefox behaviour. Actual: as in Problem.

## Risks

{c['risks'].strip()}

## Testing done / not done

{c['tested'].strip()}

## Tests upstream would want

{c['tests_wanted'].strip()}

## Related bugs

{table_bugs(c)}
## Reproduction of related bugs

Device probe on the day of writing: `ssh sailfish.usb` timed out (phone unreachable), so **no device build was tested** for any entry below; verdicts rely on bug text, code reading and the host toolchain.

{repro_md(c)}
## Suggested reviewers

{c['reviewers']}

## Before filing checklist

""" + "\n".join(f"- [ ] {x}" for x in BEFORE_FILING) + "\n"


def meta(c):
    return {
        "slug": c["slug"],
        "component": f"{c['product']}::{c['component']}",
        "summary": c["summary"],
        "type": c["bug_type"],
        "severity": c["severity"],
        "related_bugs": [{"id": n, "title": t, "status": s, "relation": r} for n, t, s, r in c["related"]],
        "files": c["files"],
        "status": c["status"],
        "readiness": c["readiness"],
        "depends_on": c["depends_on"],
        "snapshot": c["snapshot"],
        "base": BASE,
        "patch": None if c["no_patch"] else "patch.diff",
        "enter_bug_url": enter_bug_url(c),
        "repro": [{"bug": r["bug"], "verdict": r["verdict"], "steps": r["steps"],
                   "observed": r["observed"], "evidence": r["evidence"]} for r in c["repro"]],
        "tested_build": "none (phone unreachable); host cross toolchain only for chunk 02",
    }


def validate(patch_path, index):
    git("read-tree", BASE, env={"GIT_INDEX_FILE": index})
    r = git("apply", "--cached", "--check", patch_path, env={"GIT_INDEX_FILE": index}, check=False)
    return r.returncode == 0, r.stderr


def commit_draft(c):
    rev = re.split(r"[ ,(]", c["reviewers"])[0] or "REVIEWER"
    return f"Bug NNNNNNN - {c['title']}, r?{rev}"


def index_md(results):
    by = {c["slug"]: c for c in C}
    rows = ["| # | Wave | Chunk | Component | Action | Readiness | Depends on | Patch check | Repro verdict (related bug) |", "|---|---|---|---|---|---|---|---|---|"]
    for i, (slug, wave, action) in enumerate(ORDER, 1):
        c = by[slug]
        verdicts = "; ".join(f"{r['bug'] if isinstance(r['bug'], int) else r['bug']}: {r['verdict']}" for r in c["repro"] if r["bug"] != "ours" and isinstance(r["bug"], int) and r["bug"] != 1579348)
        verdicts = verdicts or "-"
        rows.append(f"| {i} | {wave} | [{slug}]({slug}/README.md) | {c['product']}::{c['component']} | {action} | {c['readiness']} | {', '.join(d.split('-')[0] for d in c['depends_on']) or '-'} | {results.get(slug, 'n/a')} | {verdicts} |")
    drafts = "\n".join(f"- `{slug}`: `{commit_draft(by[slug])}`" for slug, *_ in ORDER if not by[slug]["no_patch"] and by[slug]["readiness"] != "n/a")
    return f"""# Upstreamable chunks of the Sailfish OS Firefox fork

Generated by `ext/tools/gen.py` from `ext/tools/chunks.py` (edit those, not the output). Patches are minimal diffs against BASE
`{BASE}` (Firefox 164.0a1) taken from the committed fork patches; chunks marked snapshot depend on code other agents are refactoring.
Nothing here has been filed or pushed.

## Recommended filing order

{chr(10).join(rows)}

Waves: 1 trivial/independent; 2 small, needs one open question answered; 3 CSS-only, need screenshots; 4 compositor-specific, need device verification;
5 front-end in flux / design-dependent; 6 design discussion; 7 downstream, hold.

## Reproduction of related bugs: summary

The phone (`ssh sailfish.usb`) was unreachable (connect timeout) during this work, so no device build was tested. Verdicts:
- **Reproduced**: chunk 02 (build failure) on the host with the SFOS sysroot, see `02-sandbox-mfd-huge-mask/evidence/compile.log`. No related bug exists.
- **Same bug (by code reading only)**: 1644312 (wl_compositor v3) - closed WONTFIX; 1727815 (fullscreen refusal) is the same mechanism, *cannot reproduce here* (needs a refusing compositor).
- **Different bug**: 1751238, 1508608, 1941237, 1902949, 1660674. **Not applicable**: 1640053 and the trackers 1579348 / 1579392.
- **Cannot reproduce here**: 1837626 (Phosh/PinePhone), 1727815.
- Our own failures marked "reproduced earlier on device (not today)" rely on notes/*.md from earlier sessions.

Consequences for filing: do **not** file new bugs for 03 (comment on 1727815) or 14 (1644312 is WONTFIX); 04/05 should block 1633989 (popup tracker) and cite 1837626; the other chunks have no existing duplicate.

## Filing procedure

1. Re-check the component: `./mach file-info bugzilla-component <file>` and reviewers with the `find-reviewer` skill (README component/reviewers are heuristics).
2. Rebase `patch.diff` on current `main` (`git apply --3way`), build for desktop Linux, run `./mach format`/`./mach lint`.
3. Open `enter_bug_url` from `meta.json` (prefilled `enter_bug.cgi`, see the `bug-filing` skill and `.agents/skills/bug-filing/file-bug.py`), review text, submit by hand.
4. Commit with the Phabricator message below (group reviewers use `#`), submit with `moz-phab` only after approval.
5. Tick the chunk's "Before filing" checklist.

## Phabricator commit message drafts

{drafts}

Body template: problem in one paragraph, what the patch changes, how it was tested; reviewer after `r?`, group reviewers as `r?#group`.
"""


def main():
    index = os.path.join(EXT, ".work", "index")
    os.makedirs(os.path.dirname(index), exist_ok=True)
    results = {}
    try:
        for c in C:
            d = os.path.join(EXT, c["slug"])
            ev = os.path.join(d, "evidence")
            os.makedirs(ev, exist_ok=True)
            open(os.path.join(d, "README.md"), "w").write(readme(c))
            open(os.path.join(d, "meta.json"), "w").write(json.dumps(meta(c), indent=2) + "\n")
            for n in c["evidence_notes"]:
                shutil.copy(os.path.join(NOTES, n), os.path.join(ev, f"notes-{n}"))
            if c["slug"] in LIVE:
                open(os.path.join(ev, "live-snapshot.diff"), "w").write(live_diff(LIVE[c["slug"]]))
            if not c["no_patch"]:
                pp = os.path.join(d, "patch.diff")
                open(pp, "w").write(emit(SEL[c["slug"]]()))
                ok, err = validate(pp, index)
                results[c["slug"]] = "ok" if ok else "FAIL"
                print(c["slug"], results[c["slug"]], err.strip()[:300])
        open(os.path.join(EXT, "INDEX.md"), "w").write(index_md(results))
    finally:
        shutil.rmtree(os.path.join(EXT, ".work"), ignore_errors=True)


if __name__ == "__main__":
    main()
