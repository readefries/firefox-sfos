#!/bin/sh
# Apply patches/firefox/*.patch onto a Firefox checkout: ./apply-patches.sh [--all] [path-to-firefox]
# Each patch is tried with --3way, then with reduced context (-C1, i.e. fuzz). A patch that still fails is
# reported with its files and conflicting hunks (GitHub annotations and job summary when run in CI).
# Stops at the first failure; --all reverts the failed patch and carries on, to list every drifted patch
# (only use it on a throwaway checkout).
set -e
KEEP_GOING=
if [ "$1" = "--all" ]; then KEEP_GOING=1; shift; fi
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

# Conflicting hunks: those left with markers in unmerged files, plus git's own error lines.
report() {
  name="$1"; p="$2"
  unmerged="$(git -C "$FX" diff --name-only --diff-filter=U)"
  for f in $unmerged; do
    for n in $(grep -n '^<<<<<<<' "$FX/$f" | cut -d: -f1); do
      echo "::error file=$f,line=$n,title=$name::hunk does not apply (conflict markers from here)" >&2
    done
  done
  grep -E '^error: ' "$LOG" | sed "s/^error: /::error title=$name::/" >&2 || true
  {
    echo "### Patch failed: \`$name\`"
    echo
    echo "Files in the patch: $(grep -c '^diff --git' "$p")"
    echo
    echo '```'
    grep -E '^(error|Applied patch .* with conflicts|U )' "$LOG" | sort -u
    for f in $unmerged; do
      echo "conflict: $f (hunks at lines $(grep -n '^<<<<<<<' "$FX/$f" | cut -d: -f1 | tr '\n' ' '))"
    done
    echo '```'
    echo
    echo "Hunks that cannot be placed can be listed with: \`git -C <firefox> apply --reject patches/firefox/$name\`"
  } > "$LOG.summary"
  summary "$(cat "$LOG.summary")"
  rm -f "$LOG.summary"
}

FAILED=
for p in "$HERE"/patches/firefox/*.patch; do
  name="$(basename "$p")"
  ok=
  for opts in "$MODE" "$MODE -C1"; do
    if git -C "$FX" apply $opts "$p" >"$LOG" 2>&1; then ok=1; break; fi
    # A conflicted 3-way apply leaves markers behind; retrying on top of them would be wrong.
    [ -n "$(git -C "$FX" diff --name-only --diff-filter=U)" ] && break
  done
  if [ -n "$ok" ]; then
    cat "$LOG"; echo "applied $name"
    continue
  fi
  cat "$LOG" >&2
  echo "CONFLICT in $name: resolve in $FX, then regenerate with ./export-patches.sh" >&2
  report "$name" "$p"
  FAILED="$FAILED $name"
  [ -z "$KEEP_GOING" ] && exit 1
  files="$(git -C "$FX" diff --name-only --diff-filter=U)"
  [ -n "$files" ] && { git -C "$FX" reset -q -- $files; git -C "$FX" checkout -- $files; }
done
if [ -n "$FAILED" ]; then echo "patches that no longer apply:$FAILED" >&2; exit 1; fi
