#!/bin/sh
# Package stage/firefox (see deploy.sh) into an aarch64 RPM using the SDK container.
set -e
cd "$(dirname "$0")"
PE="distrobox-host-exec podman"
rm -rf rpmwork && mkdir rpmwork
tar -C stage -cf rpmwork/payload.tar firefox
./build-launcher.sh
cp rpm/launcher rpm/FirefoxSfos.permission rpm/firefox-sfos.desktop rpm/firefox-sfos.png rpm/firefox-sfos.spec rpmwork/
$PE exec sfos-fx rm -rf /home/mersdk/rpmwork /home/mersdk/rpmbuild
$PE cp rpmwork sfos-fx:/home/mersdk/rpmwork
$PE exec sfos-fx bash -ec 'cd ~/rpmwork; mkdir -p ~/rpmbuild/SOURCES ~/rpmbuild/BUILD; cp payload.tar ~/rpmbuild/SOURCES/firefox-sfos-payload.tar; cp launcher FirefoxSfos.permission firefox-sfos.desktop firefox-sfos.png ~/rpmbuild/SOURCES/; sed -i "s|^%setup .*|%setup -q -c -T\ncp %{_sourcedir}/launcher %{_sourcedir}/FirefoxSfos.permission %{_sourcedir}/firefox-sfos.desktop %{_sourcedir}/firefox-sfos.png .|" firefox-sfos.spec; rpmbuild -bb --target aarch64 --define "_topdir $HOME/rpmbuild" firefox-sfos.spec >/dev/null'
mkdir -p out
$PE cp sfos-fx:/home/mersdk/rpmbuild/RPMS/aarch64/firefox-sfos-164.0a1-1.aarch64.rpm out/
ls -la out
