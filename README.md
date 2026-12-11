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
| `apply-patches.sh`, `export-patches.sh` | Apply or regenerate the patch series. |
| `.github/workflows/` | Daily patch check and nightly build. |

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

After changing only front-end files (CSS, JS), `./mach build faster` is enough. Clear the dev profile's
`startupCache` before testing, because it is not invalidated by such builds.

### Continuous integration

- `rebase-check` runs daily and checks that the patches still apply to the latest upstream Firefox.
- `nightly-build` builds the RPM inside the `coderus/sailfishos-platform-sdk` container (the prepared SDK image is cached in ghcr.io as `sfos-fx:<hash>`; toolchains and ccache use the Actions cache) and publishes it as a `nightly-YYYYMMDD` prerelease. The last 7 nightlies are kept. A full Firefox build is heavy; set the repository variable
  `SFOS_RUNNER` to a larger runner label if `ubuntu-latest` is too small.

## License

Firefox is licensed under the MPL 2.0. See the upstream repository for details.
