#!/bin/sh
# Cross-compile the ELF launcher (sailjail refuses shell scripts).
set -e
cd "$(dirname "$0")"
~/.mozbuild/clang/bin/clang --target=aarch64-linux-gnu --sysroot=$PWD/sysroot/target \
  --gcc-install-dir=$PWD/sysroot/cross/lib/gcc/aarch64-meego-linux-gnu/13.4.0 \
  -fuse-ld=lld -O2 -Wall -I sysroot/target/usr/include/dbus-1.0 -I sysroot/target/usr/lib64/dbus-1.0/include \
  rpm/launcher.c -o rpm/launcher -ldbus-1
~/.mozbuild/clang/bin/clang --target=aarch64-linux-gnu --sysroot=$PWD/sysroot/target \
  --gcc-install-dir=$PWD/sysroot/cross/lib/gcc/aarch64-meego-linux-gnu/13.4.0 \
  -fuse-ld=lld -O2 -Wall -I sysroot/target/usr/include/dbus-1.0 -I sysroot/target/usr/lib64/dbus-1.0/include \
  rpm/openurl.c -o rpm/openurl -ldbus-1
~/.mozbuild/clang/bin/clang --target=aarch64-linux-gnu --sysroot=$PWD/sysroot/target \
  --gcc-install-dir=$PWD/sysroot/cross/lib/gcc/aarch64-meego-linux-gnu/13.4.0 \
  -fuse-ld=lld -O2 -Wall -I sysroot/target/usr/include/dbus-1.0 -I sysroot/target/usr/lib64/dbus-1.0/include \
  rpm/raise.c -o rpm/raise -ldbus-1
