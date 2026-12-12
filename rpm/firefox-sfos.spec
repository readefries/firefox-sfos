Name:       firefox-sfos
Version:    %{fxver}
Release:    1.sfos%{sfosrev}.g%{fxrev}
Summary:    Firefox for Sailfish OS (GTK3 / Wayland)
License:    MPLv2.0
URL:        https://github.com/mozilla-firefox/firefox
Source0:    firefox-sfos-payload.tar
AutoReqProv: no
%global debug_package %{nil}
%define __strip /bin/true
%define __os_install_post %{nil}

%description
Firefox built for Sailfish OS aarch64 with the GTK3 Wayland toolkit. Bundles
the GTK3 stack that Sailfish OS does not ship.

%prep
%setup -q -c -T
tar -xf %{SOURCE0}

%install
mkdir -p %{buildroot}%{_libexecdir} %{buildroot}%{_datadir}/dbus-1/services %{buildroot}%{_sysconfdir}/sailjail/permissions %{buildroot}/opt/%{name} %{buildroot}%{_bindir} %{buildroot}%{_datadir}/applications %{buildroot}%{_datadir}/icons/hicolor/128x128/apps
cp -a firefox/. %{buildroot}/opt/%{name}/
install -m 755 launcher %{buildroot}%{_bindir}/%{name}
install -m 755 openurl %{buildroot}%{_bindir}/%{name}-openurl
install -m 2755 raise %{buildroot}%{_libexecdir}/%{name}-raise
install -m 644 nl.readefries.FirefoxSfos.service %{buildroot}%{_datadir}/dbus-1/services/
install -m 755 firefox-sfos-set-default %{buildroot}%{_bindir}/%{name}-set-default
mkdir -p %{buildroot}%{_sysconfdir}/dconf/db/nemo.d
install -m 644 90-firefox-sfos-rotation.txt %{buildroot}%{_sysconfdir}/dconf/db/nemo.d/
install -m 644 FirefoxSfos.permission %{buildroot}%{_sysconfdir}/dconf/db/nemo.d/90-firefox-sfos-rotation.txt
%{_sysconfdir}/sailjail/permissions/FirefoxSfos.permission
install -m 644 %{name}.desktop %{buildroot}%{_datadir}/applications/%{name}.desktop
install -m 644 %{name}.png %{buildroot}%{_datadir}/icons/hicolor/128x128/apps/%{name}.png

%post
dconf update >/dev/null 2>&1 || :
update-desktop-database %{_datadir}/applications >/dev/null 2>&1 || :

%postun
dconf update >/dev/null 2>&1 || :
update-desktop-database %{_datadir}/applications >/dev/null 2>&1 || :

%files
%defattr(-,root,root,-)
/opt/%{name}
%{_bindir}/%{name}
%{_bindir}/%{name}-openurl
%{_bindir}/%{name}-set-default
%attr(2755,root,privileged) %{_libexecdir}/%{name}-raise
%{_datadir}/dbus-1/services/nl.readefries.FirefoxSfos.service
%{_sysconfdir}/sailjail/permissions/FirefoxSfos.permission
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/128x128/apps/%{name}.png
