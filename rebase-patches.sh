#!/bin/sh
# Rebase the patch series onto latest upstream main in a scratch checkout: ./rebase-patches.sh [dir]
# Exit 0: patches/firefox refreshed and BASE bumped (nothing to do if BASE is already latest; see $GITHUB_OUTPUT status=).
# Exit 1: conflicts remain; the report (failing hunks and the upstream commits that touched those files since BASE)
# is written to ${DRIFT_REPORT:-drift.md}. The scratch checkout must be disposable.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox-rebase}"
URL="${FIREFOX_URL:-https://github.com/mozilla-firefox/firefox.git}"
BASE="$(cat "$HERE/patches/firefox/BASE")"
REPORT="${DRIFT_REPORT:-drift.md}"
UPSTREAM_API="${UPSTREAM_API:-repos/mozilla-firefox/firefox}"

out() { [ -n "$GITHUB_OUTPUT" ] && echo "$1" >> "$GITHUB_OUTPUT"; return 0; }

[ -d "$FX/.git" ] || { git init -q "$FX" && git -C "$FX" remote add origin "$URL"; }
git -C "$FX" config user.email "${GIT_AUTHOR_EMAIL:-ci@users.noreply.github.com}"
git -C "$FX" config user.name "${GIT_AUTHOR_NAME:-ci}"
git -C "$FX" reset -q --hard
git -C "$FX" clean -qfd
git -C "$FX" fetch -q --depth 1 origin "${FIREFOX_REF:-main}"
git -C "$FX" checkout -q -f FETCH_HEAD
LATEST="$(git -C "$FX" rev-parse HEAD)"
out latest="$LATEST"

if [ "$LATEST" = "$BASE" ]; then
  echo "patches are already based on latest upstream $LATEST"
  out status=current
  exit 0
fi

: > "$REPORT"
if GITHUB_STEP_SUMMARY="$REPORT" "$HERE/apply-patches.sh" --all "$FX"; then
  "$HERE/export-patches.sh" "$FX"
  "$HERE/export-patches.sh" --check "$FX"
  out status=rebased
  exit 0
fi

{
  echo
  echo "Patches were made on \`$BASE\`; upstream main is \`$LATEST\`."
} >> "$REPORT"
{
  grep -o 'conflict: [^ ]*' "$REPORT" | cut -d' ' -f2
  sed -n 's/^error: patch failed: \([^:]*\):.*/\1/p; s/^error: \(.*\): does not exist.*/\1/p' "$REPORT"
} | sort -u > "$REPORT.files"
if command -v gh >/dev/null 2>&1 && since="$(gh api "$UPSTREAM_API/commits/$BASE" --jq .commit.committer.date 2>/dev/null)"; then
  {
    echo
    echo "### Upstream commits since \`$(echo "$BASE" | cut -c1-12)\` touching the conflicting files"
    while read -r f; do
      [ -n "$f" ] || continue
      echo
      echo "\`$f\`"
      gh api "$UPSTREAM_API/commits?path=$f&since=$since&per_page=15" \
        --jq '.[] | "- \(.sha[0:12]) \(.commit.message | split("\n")[0])"' 2>/dev/null || echo "- (could not list commits)"
    done < "$REPORT.files"
  } >> "$REPORT"
fi
rm -f "$REPORT.files"
out status=conflict
exit 1
