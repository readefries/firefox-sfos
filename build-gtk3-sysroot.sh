#!/bin/bash
# Cross-builds libepoxy, atk, at-spi2-core, at-spi2-atk and GTK3 (Wayland only)
# into the Sailfish OS 5.2.0.15 aarch64 sysroot, inside the `sfos-fx` container (podman or docker, see PODMAN).
# Run on the host (or in a distrobox): ./build-gtk3-sysroot.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PODMAN="${PODMAN:-distrobox-host-exec podman}"
CONTAINER="${CONTAINER:-sfos-fx}"

# Ship the patches into the container's home.
$PODMAN exec "$CONTAINER" bash -c 'rm -rf ~/patches && mkdir -p ~/patches'
for p in "$HERE"/patches/*.patch; do
  [ -e "$p" ] || continue
  $PODMAN cp "$p" "$CONTAINER":/home/mersdk/patches/
done

$PODMAN exec -i "$CONTAINER" bash -s <<'INNER'
set -euo pipefail
TARGET=SailfishOS-5.2.0.15-aarch64
SYSROOT=/srv/mer/targets/$TARGET
CROSS=/opt/cross/bin/aarch64-meego-linux-gnu
WORK=$HOME/gtk3-build
BIN=$HOME/.local/bin
MESON="python3 $BIN/meson-src/meson.py"
mkdir -p "$WORK" "$BIN"
cd "$WORK"

# ---- host tooling (SDK userland is i486; zypper's ninja/gettext are used) ----
sudo zypper --non-interactive in -y ninja gettext >/dev/null || true

# -devel packages the build needs in the target; a fresh SDK image lacks them (the list is the diff
# between a fresh image and the target this was developed in). Firefox itself needs them too.
sb2 -t "$TARGET" -m sdk-install -R zypper --non-interactive in -y \
  alsa-lib-devel cairo-devel cairo-gobject-devel dbus-glib-devel fribidi-devel gdk-pixbuf-devel \
  graphite2-devel harfbuzz-devel libev-devel libicu-devel libjpeg-turbo-devel libtiff-devel \
  libvpx-devel libwebp-devel libxkbcommon-devel nspr-devel nss-devel nss-softokn-devel \
  nss-softokn-freebl-devel nss-util-devel pango-devel pixman-devel pulseaudio-devel \
  shared-mime-info-devel wayland-devel wayland-egl-devel wayland-protocols-devel
if [ ! -d "$BIN/meson-src" ]; then
  curl -fsSL -o meson.tar.gz https://github.com/mesonbuild/meson/releases/download/1.5.2/meson-1.5.2.tar.gz
  tar xf meson.tar.gz && mv meson-1.5.2 "$BIN/meson-src"
fi

# Target-side helper tools are aarch64: run them via sb2.
for t in glib-compile-resources glib-compile-schemas glib-mkenums glib-genmarshal gdbus-codegen gtk-update-icon-cache; do
  printf '#!/bin/sh\nexec sb2 -t %s %s "$@"\n' "$TARGET" "$t" > "$BIN/$t"
  chmod +x "$BIN/$t"
done
export PATH="$BIN:/opt/cross/bin:$PATH"

# The cross gcc does not find its binutils on its own; expose them as as/ld/... via -B.
XBIN=$WORK/xbin
mkdir -p "$XBIN"
for t in as ld ld.bfd ld.gold; do ln -sf $CROSS-$t "$XBIN/$t"; done

# Sailfish's dbus-1.pc uses ${pcfiledir}, which breaks with PKG_CONFIG_SYSROOT_DIR
# (sysroot gets prepended twice); shadow it with a plain prefix=/usr variant.
PCFIX=$WORK/pcfix
mkdir -p "$PCFIX"
sed -e 's|^prefix=.*|prefix=/usr|' "$SYSROOT/usr/lib64/pkgconfig/dbus-1.pc" > "$PCFIX/dbus-1.pc"

# ---- meson cross file ----
cat > "$WORK/aarch64.cross" <<EOF
[binaries]
c = '$CROSS-gcc'
cpp = '$CROSS-g++'
ar = '$CROSS-ar'
strip = '$CROSS-strip'
ld = '$CROSS-ld'
pkg-config = 'pkg-config'
exe_wrapper = ['qemu-aarch64-static', '-L', '$SYSROOT']

[built-in options]
c_args = ['--sysroot=$SYSROOT', '-B$XBIN']
c_link_args = ['--sysroot=$SYSROOT', '-B$XBIN', '-Wl,-rpath-link,$SYSROOT/usr/lib64', '-Wl,-rpath-link,$SYSROOT/lib64']
cpp_args = ['--sysroot=$SYSROOT', '-B$XBIN']
cpp_link_args = ['--sysroot=$SYSROOT', '-B$XBIN']

[properties]
sys_root = '$SYSROOT'
pkg_config_libdir = ['$PCFIX', '$SYSROOT/usr/lib64/pkgconfig', '$SYSROOT/usr/share/pkgconfig']
needs_exe_wrapper = true

[host_machine]
system = 'linux'
cpu_family = 'aarch64'
cpu = 'aarch64'
endian = 'little'
EOF

fetch() { # url file
  [ -f "$2" ] || curl -fsSL -o "$2" "$1"
}
meson_build() { # name tarball-url dir [meson args...]
  local name=$1 url=$2 dir=$3; shift 3
  local tb; tb=$(basename "$url")
  fetch "$url" "$tb"
  rm -rf "$dir" && tar xf "$tb"
  cd "$dir"
  for p in $HOME/patches/${name}-*.patch; do [ -e "$p" ] && patch -p1 < "$p"; done
  $MESON setup _b --cross-file "$WORK/aarch64.cross" --prefix=/usr --libdir=lib64 \
    --buildtype=release "$@"
  ninja -C _b
  DESTDIR="$SYSROOT" ninja -C _b install
  cd "$WORK"
}

# Sailfish ships .pc files with prefix=/usr; with sys_root meson prepends the sysroot itself.
meson_build atk https://download.gnome.org/sources/atk/2.38/atk-2.38.0.tar.xz atk-2.38.0 \
  -Dintrospection=false -Ddocs=false

meson_build libepoxy https://github.com/anholt/libepoxy/archive/refs/tags/1.5.10.tar.gz libepoxy-1.5.10 \
  -Dx11=false -Degl=yes -Dglx=no -Dtests=false -Ddocs=false

meson_build at-spi2-core https://download.gnome.org/sources/at-spi2-core/2.44/at-spi2-core-2.44.1.tar.xz at-spi2-core-2.44.1 \
  -Dintrospection=no -Dx11=no -Ddocs=false

meson_build at-spi2-atk https://download.gnome.org/sources/at-spi2-atk/2.38/at-spi2-atk-2.38.0.tar.xz at-spi2-atk-2.38.0 \
  -Dtests=false

meson_build gtk3 https://download.gnome.org/sources/gtk+/3.24/gtk+-3.24.43.tar.xz gtk+-3.24.43 \
  -Dx11_backend=false -Dwayland_backend=true -Dbroadway_backend=false \
  -Dintrospection=false -Ddemos=false -Dexamples=false -Dtests=false \
  -Dprint_backends=file,lpr -Dcloudproviders=false -Dcolord=no -Dtracker3=false
INNER
