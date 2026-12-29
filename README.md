# Chrome Remote Desktop RPM for GNOME Wayland

Repackages Google's official Chrome Remote Desktop host as an RPM, with Google's
program files unmodified. You connect, get GNOME's login screen, and
land in a real Wayland session, even right after a reboot.

Needs GNOME 49 or newer on x86_64. Built and tested on Fedora; other RPM-based
distros may need small changes to the spec. Unofficial, not affiliated with Google.

## Install

```sh
sudo dnf install rpm-build systemd-rpm-macros gnupg2 python3 binutils zstd
./build.sh
sudo dnf install ./dist/chrome-remote-desktop-*.rpm
```

## Set up

1. Open <https://remotedesktop.google.com/headless>, choose
   **Begin > Next > Authorize**, and copy the **Debian Linux** command.
2. Add `--host-type=gdm-managed` to the end and run it as your normal user.
3. Connect from <https://remotedesktop.google.com/access> and log in.

Turn off automatic suspend, and keep SSH as a way back in.

## Update

There are no automatic updates. Run `./build.sh` again and install the new RPM.

## Uninstall

```sh
sudo dnf remove chrome-remote-desktop
sudo rm -rf /etc/chrome-remote-desktop   # registration and PIN data
```

Then remove the machine at <https://remotedesktop.google.com/access>.

## License

The recipe is MIT licensed. Chrome Remote Desktop is Google's software under
Google's terms, so **do not publish the RPM you build**.

On KDE Plasma, see
[ArzykDev/chrome-remote-desktop-rpm](https://github.com/ArzykDev/chrome-remote-desktop-rpm),
whose download and verification approach this recipe follows.
