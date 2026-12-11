#!/bin/sh
# Create the `sfos-fx` SDK container (docker or podman) and the sysroot/ directory the build needs.
# Used by CI; locally you normally already have both. ENGINE=podman ./ci-sysroot.sh also works.
set -e
cd "$(dirname "$0")"
ENGINE=${ENGINE:-docker}
IMAGE=${SDK_IMAGE:-coderus/sailfishos-platform-sdk:5.2.0.15}
$ENGINE rm -f sfos-fx >/dev/null 2>&1 || true
$ENGINE run -d --privileged --name sfos-fx "$IMAGE" sleep infinity >/dev/null
PODMAN=$ENGINE ./build-gtk3-sysroot.sh
rm -rf sysroot && mkdir sysroot
$ENGINE cp sfos-fx:/srv/mer/targets/SailfishOS-5.2.0.15-aarch64 sysroot/target
$ENGINE cp sfos-fx:/opt/cross sysroot/cross
