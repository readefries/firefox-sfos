#!/bin/sh
# Print the identity of a build: <upstream sha>-<hash of everything in this repo that shapes the RPM>.
# Usage: ./build-key.sh <upstream-sha>. Recorded in the UPSTREAM file / nightly notes so CI can skip unchanged nightlies.
set -e
cd "$(dirname "$0")"
sum=$(git ls-files -z patches rpm mozconfig-sfos '*.sh' | xargs -0 cat | sha256sum | cut -c1-16)
echo "$1-$sum"
