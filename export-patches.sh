#!/bin/sh
# Regenerate patches/firefox from a Firefox checkout (tracked, staged and untracked files, versus BASE):
#   ./export-patches.sh [path-to-firefox]            write the series; BASE becomes the checkout's HEAD
#   ./export-patches.sh --check [path-to-firefox]    apply the series to BASE in a scratch index and fail
#                                                    if the result differs from the checkout
# patches/series.map assigns every file to a patch; an unmapped file is an error.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
MODE=export
if [ "$1" = --check ]; then MODE=check; shift; fi
FX="${1:-$HERE/../firefox}"
exec python3 - "$HERE" "$FX" "$MODE" <<'PY'
import fnmatch, os, shutil, subprocess, sys, tempfile

here, fx, mode = sys.argv[1:4]
pdir = here + '/patches/firefox'


def git(*args, env=None):
    return subprocess.run(['git', '-C', fx] + list(args), check=True, env=env,
                          stdout=subprocess.PIPE).stdout


def live_index():
    # Copy of the real index (keeps the stat cache, so it is fast) with every working-tree change added.
    gitdir = os.path.join(fx, git('rev-parse', '--git-dir').decode().strip())
    idx = tempfile.mktemp(prefix='sfos-index-')
    shutil.copy(os.path.join(gitdir, 'index'), idx)
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    git('add', '-A', env=env)
    return idx, env


def read_map():
    rules = []
    for line in open(here + '/patches/series.map'):
        line = line.split('#')[0].split()
        if line:
            rules.append((line[0], line[1]))
    return rules


def export():
    base = git('rev-parse', 'HEAD').decode().strip()
    rules = read_map()
    idx, env = live_index()
    try:
        files = git('diff', '--cached', '--name-only', '--no-renames', '-z', base, env=env).decode().split('\0')[:-1]
        order = list(dict.fromkeys(p for p, _ in rules))
        groups = {p: [] for p in order}
        unmapped = []
        for f in files:
            for p, g in rules:
                if fnmatch.fnmatchcase(f, g):
                    groups[p].append(f)
                    break
            else:
                unmapped.append(f)
        if unmapped:
            sys.exit('error: files not in patches/series.map:\n  ' + '\n  '.join(unmapped))
        for f in os.listdir(pdir):
            if f.endswith('.patch') and f not in groups:
                sys.exit('error: %s is not listed in patches/series.map' % f)
        for p in order:
            path = pdir + '/' + p
            if groups[p]:
                data = git('diff', '--cached', '--binary', '--no-renames', '--full-index', base, '--', *groups[p], env=env)
                open(path, 'wb').write(data)
                print('%s: %d files' % (p, len(groups[p])))
            elif os.path.exists(path):
                os.remove(path)
                print('%s: now empty, removed' % p)
        open(pdir + '/BASE', 'w').write(base + '\n')
    finally:
        os.path.exists(idx) and os.remove(idx)


def check():
    base = open(pdir + '/BASE').read().strip()
    idx = tempfile.mktemp(prefix='sfos-check-index-')
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    lidx = None
    try:
        git('read-tree', base, env=env)
        for p in sorted(f for f in os.listdir(pdir) if f.endswith('.patch')):
            r = subprocess.run(['git', '-C', fx, 'apply', '--cached', pdir + '/' + p], env=env,
                               stderr=subprocess.PIPE)
            if r.returncode:
                sys.exit('FAIL: %s does not apply to BASE %s:\n%s' % (p, base[:12], r.stderr.decode()))
        want = git('write-tree', env=env).decode().strip()
        lidx, lenv = live_index()
        have = git('write-tree', env=lenv).decode().strip()
    finally:
        for i in (idx, lidx):
            i and os.path.exists(i) and os.remove(i)
    if want != have:
        print('FAIL: BASE + patches differs from the checkout:')
        print(git('diff-tree', '-r', '--stat', '--no-renames', want, have).decode())
        sys.exit(1)
    print('OK: BASE + patches == checkout (tree %s)' % have[:12])


export() if mode == 'export' else check()
PY
