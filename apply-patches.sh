#!/bin/sh
# Apply patches/firefox/*.patch onto a Firefox checkout: ./apply-patches.sh [path-to-firefox]
# Stops at the first patch that no longer applies and reports which patch, which files and which hunks
# failed (also to the GitHub job summary when run in CI).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox}"
BASE="$(cat "$HERE/patches/firefox/BASE")"
LOG="$(mktemp)"
trap 'rm -f "$LOG"' EXIT

summary() {
  [ -n "$GITHUB_STEP_SUMMARY" ] && printf '%s\n' "$@" >> "$GITHUB_STEP_SUMMARY"
  return 0
}

# --3way needs the blobs of the commit the patches were made on, which a shallow clone may lack.
MODE=--3way
if ! git -C "$FX" cat-file -e "$BASE^{commit}" 2>/dev/null; then
  if git -C "$FX" fetch --quiet --depth 1 origin "$BASE" 2>/dev/null; then
    echo "fetched BASE $BASE"
  else
    MODE=
    echo "warning: BASE $BASE is not available (shallow clone?); applying without --3way, fuzz and moved context will fail" >&2
    summary "**Note:** BASE \`$BASE\` could not be fetched, patches were applied without \`--3way\`."
  fi
fi

for p in "$HERE"/patches/firefox/*.patch; do
  name="$(basename "$p")"
  if git -C "$FX" apply $MODE "$p" >"$LOG" 2>&1; then
    cat "$LOG"; echo "applied $name"
    continue
  fi
  cat "$LOG" >&2
  echo "CONFLICT in $name: resolve in $FX, then regenerate with ./export-patches.sh" >&2
  {
    echo "### Patch failed: \`$name\`"
    echo
    echo "Files in the patch: $(grep -c '^diff --git' "$p")"
    echo
    echo '```'
    grep -E '^(error|Applied patch .* with conflicts|U |Falling back)' "$LOG" | sort -u
    git -C "$FX" diff --name-only --diff-filter=U | sed 's/^/conflict: /'
    echo '```'
    echo
    echo "Hunks that cannot be placed can be listed with: \`git -C <firefox> apply --reject $name\`"
  } > "$LOG.summary"
  summary "$(cat "$LOG.summary")"
  rm -f "$LOG.summary"
  exit 1
done
