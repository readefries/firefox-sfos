#!/bin/sh
# Cross-compile im-maliit.so for Sailfish OS aarch64 using the Firefox sysroot.
set -e
cd "$(dirname "$0")"
SFOS=$(cd .. && pwd)/sysroot
SYSROOT=$SFOS/target
GCCDIR=$SFOS/cross/lib/gcc/aarch64-meego-linux-gnu/13.4.0
CLANG=${CLANG:-$HOME/.mozbuild/clang/bin/clang}
export PKG_CONFIG_SYSROOT_DIR=$SYSROOT
export PKG_CONFIG_LIBDIR=$SYSROOT/usr/lib64/pkgconfig:$SYSROOT/usr/share/pkgconfig
unset PKG_CONFIG_PATH
mkdir -p out
FLAGS="--target=aarch64-linux-gnu --sysroot=$SYSROOT --gcc-install-dir=$GCCDIR -fuse-ld=lld"
$CLANG $FLAGS -shared -fPIC -O2 -Wall -Wextra -Wno-unused-parameter -Wno-deprecated-declarations \
  $(pkg-config --cflags gtk+-3.0 gio-unix-2.0 wayland-client) im-maliit.c -o out/im-maliit.so \
  $(pkg-config --libs gtk+-3.0 gio-2.0 wayland-client) -Wl,-z,defs -Wl,--as-needed
for t in test-entry.c; do
  [ -f "$t" ] && $CLANG $FLAGS -O2 -Wall -Wno-deprecated-declarations $(pkg-config --cflags gtk+-3.0) "$t" \
    -o out/${t%.c} $(pkg-config --libs gtk+-3.0) -Wl,-rpath-link,$SYSROOT/usr/lib64 || true
done
$CLANG $FLAGS -O2 -Wall $(pkg-config --cflags gio-2.0) mock-server.c -o out/mock-server $(pkg-config --libs gio-2.0) -Wl,-rpath-link,$SYSROOT/usr/lib64
echo built out/im-maliit.so
