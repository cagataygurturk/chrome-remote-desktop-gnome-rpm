# Repackages Google's .deb unmodified. For personal use: Google's terms do not
# allow redistributing the binaries, so do not publish the resulting RPM.
# Leave the binaries exactly as Google built them: no stripping, no debug package.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
# The host ships its own private library; keep it out of rpm's dependency data.
%global __provides_exclude_from ^/opt/google/.*$
%global __requires_exclude ^libremoting_core\\.so.*$
%global crd /opt/google/chrome-remote-desktop

Name:           chrome-remote-desktop
Version:        %{crd_version}
Release:        1.gnome
# Summary, URL and description are Google's own, from the .deb.
Summary:        Chrome Remote Desktop Beta
License:        LicenseRef-Google-Chrome-Remote-Desktop
URL:            https://chrome.google.com/remotedesktop
ExclusiveArch:  x86_64
BuildRequires:  systemd-rpm-macros
# GNOME 49+ is what Google supports for the login-screen (gdm-managed) mode.
Requires:       gdm >= 49
Requires:       gnome-shell >= 49
# PipeWire carries the screen capture; the rest is used by the host's scripts.
Requires:       pipewire wireplumber polkit procps-ng psmisc xdg-utils
Requires:       python3 python3-dbus python3-packaging python3-psutil python3-pyxdg

%description
Chrome Remote Desktop allows you to securely access your computer over the
Internet through the Chrome browser or a Chromebook.

%install
cp -a %{_sourcedir}/root/. %{buildroot}/
# rpm only finds library dependencies in executable files.
chmod 755 %{buildroot}%{crd}/libremoting_core.so
# Debian only: the cron job sets up Google's apt repository.
rm -r %{buildroot}/etc/cron.daily
rm -rf %{buildroot}/usr/share/doc %{buildroot}/usr/share/lintian
# The .deb still has some units in /lib, which is a symlink on Fedora.
if [ -d %{buildroot}/lib ]; then
    install -d %{buildroot}%{_unitdir}
    mv %{buildroot}/lib/systemd/system/* %{buildroot}%{_unitdir}/
    rm -r %{buildroot}/lib
fi
install -m644 %{_sourcedir}/chrome-remote-desktop.pam %{buildroot}/etc/pam.d/chrome-remote-desktop
# Same three sandbox users that the .deb creates.
install -d %{buildroot}%{_sysusersdir}
cat > %{buildroot}%{_sysusersdir}/chrome-remote-desktop.conf <<EOF
u _crd_network - "Chrome Remote Desktop network process"
u _crd_peer_connection - "Chrome Remote Desktop peer connection process"
u _crd_crashpad - "Chrome Remote Desktop crash handler"
EOF
# The host keeps its registration and PIN data here.
install -d %{buildroot}/etc/chrome-remote-desktop
# List every file outside /etc, so new files in a future release are picked up.
(cd %{buildroot} && find . \( -type f -o -type l \) -printf '/%%P\n' | grep -v '^/etc/' | sed 's/.*/"&"/') > %{_builddir}/files.list

%post
systemd-sysusers %{_sysusersdir}/chrome-remote-desktop.conf || :
systemctl daemon-reload || :
# Prepares the environment of desktop sessions; the .deb enables it too.
systemctl --global enable chrome-remote-desktop-environment.service >/dev/null 2>&1 || :
# $1 is greater than 1 on an upgrade.
if [ $1 -gt 1 ]; then
    # As in the .deb: SIGUSR2 is a clean exit that leaves desktop sessions running.
    pkill -USR2 -f '^%{crd}/' || :
    sleep 3
    if systemctl -q is-enabled chrome-remote-desktop.service 2>/dev/null; then
        systemctl restart --no-block chrome-remote-desktop.service || :
    fi
fi

%preun
# $1 is 0 on removal, but not on an upgrade.
if [ $1 -eq 0 ]; then
    systemctl disable --now chrome-remote-desktop.service >/dev/null 2>&1 || :
    systemctl --global disable chrome-remote-desktop-environment.service >/dev/null 2>&1 || :
fi

%files -f %{_builddir}/files.list
%dir %{crd}
%dir %{crd}/remoting_locales
%dir /etc/chrome-remote-desktop
%config(noreplace) /etc/pam.d/chrome-remote-desktop
%config(noreplace) /etc/opt/chrome/native-messaging-hosts/*.json
