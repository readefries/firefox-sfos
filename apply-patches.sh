#!/bin/sh
# Apply patches/firefox/*.patch onto a Firefox checkout: ./apply-patches.sh [path-to-firefox]
# Stops at the first patch that no longer applies and names it so it can be refreshed.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox}"
for p in "$HERE"/patches/firefox/*.patch; do
  if git -C "$FX" apply --3way "$p"; then echo "applied $(basename "$p")"
  else echo "CONFLICT in $(basename "$p"): resolve in $FX, then regenerate with ./export-patches.sh" >&2; exit 1; fi
done
