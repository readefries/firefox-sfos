#!/bin/sh
# Cross-compile the ELF launcher (sailjail refuses shell scripts).
set -e
cd "$(dirname "$0")"
~/.mozbuild/clang/bin/clang --target=aarch64-linux-gnu --sysroot=$PWD/sysroot/target \
  --gcc-install-dir=$PWD/sysroot/cross/lib/gcc/aarch64-meego-linux-gnu/13.4.0 \
  -fuse-ld=lld -O2 -Wall rpm/launcher.c -o rpm/launcher
