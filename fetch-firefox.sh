#!/bin/sh
# Prepare a patched Firefox checkout: ./fetch-firefox.sh [dir]
# Tracks upstream main. If the patches no longer apply there, falls back to the last upstream commit they were
# known to build on (patches/firefox/LAST_GOOD, else BASE), says so in the job summary and sets
# `base=latest|fallback` and `rev=<sha>` in $GITHUB_OUTPUT.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox}"
URL="${FIREFOX_URL:-https://github.com/mozilla-firefox/firefox.git}"

out() { [ -n "$GITHUB_OUTPUT" ] && echo "$1" >> "$GITHUB_OUTPUT"; return 0; }
summary() { [ -n "$GITHUB_STEP_SUMMARY" ] && printf '%s\n' "$@" >> "$GITHUB_STEP_SUMMARY"; return 0; }

[ -d "$FX/.git" ] || { git init -q "$FX" && git -C "$FX" remote add origin "$URL"; }
git -C "$FX" config user.email "${GIT_AUTHOR_EMAIL:-ci@users.noreply.github.com}"
git -C "$FX" config user.name "${GIT_AUTHOR_NAME:-ci}"

checkout() {
  git -C "$FX" reset -q --hard
  git -C "$FX" clean -qfd
  git -C "$FX" fetch -q --depth 1 origin "$1"
  git -C "$FX" checkout -q -f FETCH_HEAD
}

checkout "${FIREFOX_REF:-main}"
LATEST="$(git -C "$FX" rev-parse HEAD)"
if "$HERE/apply-patches.sh" "$FX"; then
  out base=latest; out rev="$LATEST"
  echo "patches applied on latest upstream $LATEST"
  exit 0
fi

GOOD="$(cat "$HERE/patches/firefox/LAST_GOOD" 2>/dev/null || cat "$HERE/patches/firefox/BASE")"
summary "### :warning: Building on a stale Firefox base" \
  "The patches do not apply to upstream \`$LATEST\`; falling back to the last known-good \`$GOOD\`. Refresh the patches (see the conflict report above)."
echo "::warning::patches do not apply to upstream $LATEST; building on last known-good $GOOD"
checkout "$GOOD"
"$HERE/apply-patches.sh" "$FX"
out base=fallback; out rev="$GOOD"
