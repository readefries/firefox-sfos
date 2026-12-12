#!/bin/sh
# Check out latest upstream Firefox main and apply the patches: ./fetch-firefox.sh [dir]
# Fails (with the conflicting patch, file and hunk reported) when they no longer apply; the `rebase` workflow
# refreshes the patches in that case.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox}"
URL="${FIREFOX_URL:-https://github.com/mozilla-firefox/firefox.git}"

[ -d "$FX/.git" ] || { git init -q "$FX" && git -C "$FX" remote add origin "$URL"; }
git -C "$FX" config user.email "${GIT_AUTHOR_EMAIL:-ci@users.noreply.github.com}"
git -C "$FX" config user.name "${GIT_AUTHOR_NAME:-ci}"
git -C "$FX" reset -q --hard
git -C "$FX" clean -qfd
git -C "$FX" fetch -q --depth 1 origin "${FIREFOX_REF:-main}"
git -C "$FX" checkout -q -f FETCH_HEAD
echo "upstream $(git -C "$FX" rev-parse HEAD)"
"$HERE/apply-patches.sh" "$FX"
