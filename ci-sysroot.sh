#!/bin/sh
# Create the `sfos-fx` SDK container (docker or podman) and the sysroot/ directory the build needs.
# SKIP_SETUP=1 with SDK_IMAGE=<prebuilt image> only extracts the sysroot. Used by CI; locally you normally already have both. ENGINE=podman ./ci-sysroot.sh also works.
set -e
cd "$(dirname "$0")"
ENGINE=${ENGINE:-docker}
IMAGE=${SDK_IMAGE:-coderus/sailfishos-platform-sdk:5.2.0.15}
$ENGINE rm -f sfos-fx >/dev/null 2>&1 || true
$ENGINE run -d --privileged --name sfos-fx "$IMAGE" sleep infinity >/dev/null
[ -n "$SKIP_SETUP" ] || PODMAN=$ENGINE ./build-gtk3-sysroot.sh
rm -rf sysroot && mkdir -p sysroot/target sysroot/cross
# tar rather than `cp`: extracting as a non-root user must not try to chown to the container's uids.
$ENGINE exec -u root sfos-fx tar -C /srv/mer/targets/SailfishOS-5.2.0.15-aarch64 --exclude='./dev/*' -cf - . | tar -C sysroot/target --no-same-owner --no-same-permissions -xf -
$ENGINE exec -u root sfos-fx tar -C /opt/cross -cf - . | tar -C sysroot/cross --no-same-owner --no-same-permissions -xf -
