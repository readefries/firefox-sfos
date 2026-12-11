#!/bin/sh
# Regenerate patches/firefox from the working-tree changes of a Firefox checkout.
# Files already in an existing patch stay in it; new files go into 0006-fenix-style-ui.patch.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox}"
python3 - "$HERE" "$FX" <<'PY'
import subprocess, re, glob, sys
here, fx = sys.argv[1:3]
o = here + '/patches/firefox'
files = subprocess.check_output(['git', '-C', fx, 'diff', '--name-only']).decode().split()
owner = {}
for p in sorted(glob.glob(o + '/000[1-5]*.patch')):
    for f in re.findall(r'^\+\+\+ b/(.*)$', open(p).read(), re.M):
        owner[f] = p
groups = {}
for f in files:
    groups.setdefault(owner.get(f, o + '/0006-fenix-style-ui.patch'), []).append(f)
for p, fs in groups.items():
    open(p, 'w').write(subprocess.check_output(['git', '-C', fx, 'diff', '--binary', '--'] + fs).decode())
open(o + '/BASE', 'w').write(subprocess.check_output(['git', '-C', fx, 'rev-parse', 'HEAD']).decode())
PY
