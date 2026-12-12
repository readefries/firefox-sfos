# Firefox for Sailfish OS

Desktop Firefox (GTK3, Wayland only) cross-compiled for aarch64 Sailfish OS, with a phone layout:
a bottom toolbar, a trimmed menu, touch support and a sandboxed (sailjail) package.
Upstream Firefox is not forked: our changes are a small patch series in `patches/firefox/`.

| Web page | Menu |
|---|---|
| ![A web page](docs/webpage.png) | ![The menu](docs/menu.png) |

Status: experimental. Tested on a Jolla phone running Sailfish OS 5.2 (aarch64). Hardware-accelerated
rendering does not work yet (software WebRender is used), and some features are untested.
See [TODO.md](TODO.md).

## Install

Download the latest `firefox-sfos-*.aarch64.rpm` from the
[nightly releases](../../releases) (or build it, see below), copy it to the phone and install it as root:

```
scp firefox-sfos-*.aarch64.rpm defaultuser@<phone>:
devel-su rpm -Uvh --force --nodeps firefox-sfos-*.aarch64.rpm
```

Start **Firefox** from the launcher. It runs in a sailjail sandbox using `FirefoxSfos.permission`.
Logs go to `~/.cache/firefox-sfos.log`.

### Default browser

Sailfish OS has no default-browser setting or "open with" chooser. Links tapped in other apps go through `libcontentaction`, which reads
`$XDG_DATA_HOME/applications/mimeapps.list` (`~/.local/share/applications/mimeapps.list`) and the system lists, **not**
`~/.config/mimeapps.list` that `xdg-mime default` writes. With no entry there it takes the first `mimeinfo.cache` entry (currently Atlantic).
Set the default with `lca-tool`, as `defaultuser`:

```
for m in x-scheme-handler/http x-scheme-handler/https text/html application/xhtml+xml; do lca-tool --setmimedefault $m firefox-sfos; done
lca-tool --scheme --printdefault https://example.com
```

To go back, run `lca-tool --resetmimedefault <mime>` for each type. `xdg-open` and `gio open` use `~/.config/mimeapps.list`, so
`xdg-mime default firefox-sfos.desktop x-scheme-handler/http x-scheme-handler/https text/html` makes them agree.

#### Raising the window on a link

A link from another app starts a second `firefox-sfos` (lipstick launches the desktop entry, or `firefox-sfos-openurl` runs it). That
process hands the URL to the running Firefox and exits, so lipstick is left with a launch card and a spinner and nothing raises the
existing window (GTK's `present()` does nothing: lipstick has no xdg-activation). Lipstick raises a window only for callers in the
`privileged` group (`WindowModel.raiseProcessWindow`, what `single-instance` calls for stock apps). The launcher therefore calls
`nl.readefries.FirefoxSfos.Raise` on every start (allowed by `dbus-user.talk` in `FirefoxSfos.permission`); the D-Bus-activated
`firefox-sfos-openurl --raise` runs `/usr/libexec/firefox-sfos-raise`, a setgid `privileged` binary that does only that call.
The launcher log is appended to (it used to be truncated by the second launch).

Which upstream Firefox an RPM was built from is recorded in the RPM version and release
(`<firefox version>-1.sfos<N>.g<upstream commit>`) and in `/opt/firefox-sfos/UPSTREAM`.

## Repository layout

| Path | Purpose |
|---|---|
| `patches/firefox/` | Patches against upstream Firefox. `BASE` is the commit they were made on. |
| `mozconfig-sfos` | Cross-compile configuration. |
| `build-gtk3-sysroot.sh`, `maliit-im/` | GTK3 and the Maliit input method plugin for the Sailfish sysroot. |
| `rpm/` | Spec file, launcher, sailjail permission file, desktop file and default prefs (`sfos.js`). |
| `deploy.sh`, `build-rpm.sh` | Package a build, copy it to a phone, or build the RPM. |
| `apply-patches.sh`, `export-patches.sh`, `patches/series.map` | Apply or regenerate the patch series; the map assigns each Firefox file to a patch. |
| `tests/smoke/` | Marionette smoke tests of the phone layout, run on the phone. |
| `tools-ft/dev-run.sh` | Launcher for the dev copy in `~/ffsfos` (purges stale caches like `rpm/launcher`). |
| `.github/workflows/` | Daily patch check and nightly build. |

## Fork prefs

Native workarounds are off upstream and enabled in `rpm/sfos.js`:

| Pref | Effect |
|---|---|
| `widget.wayland.redirect-touch-to-popup` | Replay touches landing on an open popup as pointer events on it (lipstick sends them to the parent surface). |
| `widget.wayland.keep-popups-on-focus-transfer` | Don't roll up menus when keyboard focus moves to one of the open popups. |
| `widget.wayland.emulate-fullscreen` | Complete fullscreen transitions locally when the compositor ignores `set_fullscreen`. |
| `widget.wayland.constrain-popups-to-window` | Flip/constrain popups to the window in layout. |
| `apz.longtap_contextmenu.enabled` | Long tap fires a contextmenu event (set false to only select text). |
| `browser.window.phone-layout.cover` | App cover: a card in the home screen switcher with the tab count, tab favicons and a new tab button (needs the phone layout). See `notes/app-cover.md`. |
| `browser.window.phone-layout.autohide` | Hide the bottom toolbox while scrolling down: `landscape` (the fork default; only when the window is wider than tall), `always` or `never` (upstream default). See `notes/autohide.md`. |
| `dom.meta-viewport.ignore-in-internal-pages` | Chrome, about: and moz-extension: documents lay out at the window width. |

### Rotation

Firefox needs no code to rotate: lipstick itself rotates xdg-shell windows and sends a
swapped-size configure, but only when the hidden setting is on (off by default, no UI). The RPM
ships it as a system dconf default (`/etc/dconf/db/nemo.d/90-firefox-sfos-rotation.txt`, applied by
`dconf update` in `%post`), which affects all xdg-shell windows. Manually:

    dconf write /desktop/lipstick-jolla-home/xdg_window_rotation true

The phone layout (toolbox at the bottom) works at landscape sizes. The Maliit IM module follows the
rotation (wl_output transform, polled every 300 ms while the keyboard is active) and announces
0/90/270 to maliit-server. To force an orientation from ssh without the sensor:
`dconf write /lipstick/orientationLock "'landscape'"` (also `landscape-inverted`, `portrait`;
restore with `'dynamic'`). Inverted portrait is ignored by lipstick on phones. See `notes/rotation.md`.
In landscape the toolbox auto-hides when the page scrolls down (see `notes/autohide.md`).

## Build

You need a Linux machine with `podman` (optionally via distrobox), a Firefox checkout next to this
repository, and a few hours.

1. **Sailfish SDK build engine.** A podman container named `sfos-fx` holding the Sailfish SDK with the
   `SailfishOS-5.2.0.15-aarch64` target (override with `CONTAINER` and `PODMAN`).
2. **Firefox source.** Clone `https://github.com/mozilla-firefox/firefox` to `../firefox`, check out the
   commit in `patches/firefox/BASE` (or a newer one) and apply the patches:

   ```
   git clone https://github.com/mozilla-firefox/firefox ../firefox
   git -C ../firefox checkout "$(cat patches/firefox/BASE)"
   ./apply-patches.sh
   ```

   If a patch no longer applies, fix the conflict in `../firefox`, then run `./export-patches.sh`.
3. **Sysroot.** Build GTK3 and the Maliit plugin into the sysroot (once):

   ```
   ./build-gtk3-sysroot.sh
   ```

   `sysroot/` must then hold `target/` and `cross/` copied from the SDK.
4. **Paths.** `mozconfig-sfos` resolves everything relative to its own location; no editing needed.
   `ci-sysroot.sh` does steps 3 in one go with docker (it creates the `sfos-fx` container and fills `sysroot/`).
5. **Compile Firefox.**

   ```
   cd ../firefox
   MOZCONFIG=/path/to/firefox-sfos/mozconfig-sfos ./mach build
   ```

6. **Package.**

   ```
   cd ../firefox-sfos
   ./deploy.sh --no-device   # stage the build with the bundled GTK libraries
   ./build-rpm.sh            # writes out/firefox-sfos-<version>.aarch64.rpm
   ```

   `./deploy.sh` without `--no-device` also copies the staged build to `~/ffsfos` on a phone reachable as
   `sailfish.usb`, for quick tests without installing the RPM.

After changing only front-end files (CSS, JS), `./mach build faster` is enough. Start the dev copy with
`~/ffsfos/dev-run.sh` (copied there by `deploy.sh`): like the RPM launcher it passes `-purgecaches` when
`omni.ja` changed, because the startup cache is not invalidated by such builds.

### Patch series

`./export-patches.sh` writes `patches/firefox/*.patch` from the Firefox checkout's tracked, staged and untracked
changes against its HEAD (which becomes `BASE`). Every changed file must match a line of `patches/series.map`
(`<patch> <glob>`, first match wins); a new file that is not mapped makes the export fail, so add it there.
`./export-patches.sh --check` applies the series to `BASE` in a scratch index and fails if the result differs
from the checkout. `apply-patches.sh` fetches `BASE` when a shallow clone lacks it and names the failing patch and files.

### Smoke tests

```
flock /tmp/phone.lock tests/smoke/run.py
```

Starts the dev copy in `~/ffsfos` headless (1032x2272) on the phone (`sailfish.usb`, fresh profile, Marionette
forwarded to port 2828) and checks: phone layout and bottom toolbar, the tab tray, and that the app menu,
all-tabs, extensions and page-action panels open inside the window, above `#navigator-toolbox` and about as wide as
the window, and the toolbox auto-hide (hide, peek, reveal handle, urlbar focus, tab switch). A second session with `browser.window.phone-layout=false` checks the desktop layout is intact.
It prints a PASS/FAIL table and exits non-zero on any failure. Run `./deploy.sh` first so the copy is current;
`--no-launch` tests an already running Firefox, `--only phone|desktop` runs one session.

### Continuous integration

- `rebase-check` runs daily and on patch changes: it applies the series to the latest upstream `main` (`fetch-firefox.sh`) and
  is red on patch drift, naming the failing patch, file and hunk.
- `rebase` runs daily (before `rebase-check`) and on demand: if `BASE` is behind upstream `main` it re-applies the series with
  `--3way`, re-exports the patches and bumps `BASE` (`rebase-patches.sh`). When that is clean it pushes `auto/rebase-<sha>` and
  opens a PR; otherwise it opens or refreshes an issue listing the conflicting hunks and the upstream commits that touched
  those files since `BASE`. It needs only `GITHUB_TOKEN`, with "Allow GitHub Actions to create and approve pull requests" enabled.
  Resolve conflicts by running `./rebase-patches.sh`, fixing the markers in the scratch checkout (`../firefox-rebase`) and
  `./export-patches.sh ../firefox-rebase`. `./apply-patches.sh [--all]` applies the series locally (`--all` carries on and reverts failed patches: throwaway checkouts only).
- `nightly-build` runs after a green `rebase-check`, always builds latest upstream `main` with the patches applied (it fails on conflicts) and builds the RPM inside the `coderus/sailfishos-platform-sdk` container (the prepared SDK image is cached in ghcr.io as `sfos-fx:<hash>`; toolchains and ccache use the Actions cache) and publishes it as a `nightly-YYYYMMDD` prerelease. The last 7 nightlies are kept. A full Firefox build is heavy; set the repository variable
  `SFOS_RUNNER` to a larger runner label if `ubuntu-latest` is too small.
  Caching: the Actions cache (10G per repo) holds the weekly toolchains, one ccache (`CCACHE_MAXSIZE` 5G, zstd; refreshed only on
  default-branch runs, older ccache entries are deleted after each save) and sccache entries for Rust (`SFOS_SCCACHE` in `mozconfig-sfos`, GitHub Actions backend).
  A publishing run (the scheduled one, or a dispatch with `publish`) is skipped when the newest `nightly-*` release already has the
  same `build-key` (upstream `main` sha plus a hash of the patches, `rpm/`, `mozconfig-sfos` and scripts, see `build-key.sh`).
  Manual runs (Actions > nightly-build > Run workflow) take two inputs: `force` builds regardless of that check, and
  `fresh_caches` first deletes all Actions caches (toolchains, ccache, sccache) and rebuilds from scratch, e.g. after a poisoned cache.

## License

Firefox is licensed under the MPL 2.0. See the upstream repository for details.

### Apps that call the Sailfish Browser directly

Many native apps skip mimeapps and call `openUrl(as)` on the D-Bus name
`org.sailfishos.browser.ui` (path `/ui`). The RPM ships `firefox-sfos-openurl`,
a small helper that claims that name (and `org.sailfishos.browser`) and starts
Firefox with the URLs. Enable it per user with:

    firefox-sfos-set-default          # undo with --undo

This writes D-Bus service overrides to `~/.local/share/dbus-1/services/` and
sets the lca defaults. A running Sailfish Browser keeps owning the names, so
log out or reboot (ideally after removing sailfish-browser). The helper exits
after a few idle seconds.
