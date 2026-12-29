#!/bin/bash
# Repackages Google's official Chrome Remote Desktop .deb as a Fedora RPM.
# Google's program files are not modified. Run as a normal user; prints the RPM path.
# Needs: sudo dnf install rpm-build systemd-rpm-macros gnupg2 python3 binutils zstd
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=https://dl.google.com/linux/chrome-remote-desktop/deb
# Google's Linux package signing key, as listed on https://www.google.com/linuxrepositories/
google_fpr=EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796

# Everything happens in a temporary directory; only the RPM is kept, in dist/.
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
get() { curl -fsS --proto =https --retry 3 -o "$work/$1" "$2"; }

# Verify Google's apt repository the way apt does. Each step vouches for the next:
# pinned key -> Release (signature) -> Packages (checksum) -> .deb (checksum)
export GNUPGHOME=$work/gnupg; mkdir -m700 "$GNUPGHOME"
get key.pub https://dl.google.com/linux/linux_signing_key.pub
gpg -q --batch --import "$work/key.pub"
gpg -q --batch --export "$google_fpr" > "$work/google.gpg"
[[ -s $work/google.gpg ]] || { echo "Google's pinned key was not found" >&2; exit 1; }
get Release "$repo/dists/stable/Release"
get Release.gpg "$repo/dists/stable/Release.gpg"
gpgv -q --keyring "$work/google.gpg" "$work/Release.gpg" "$work/Release"
get Packages "$repo/dists/stable/main/binary-amd64/Packages"
sum=$(awk '$3=="main/binary-amd64/Packages" && length($1)==64 {print $1}' "$work/Release")
echo "$sum  $work/Packages" | sha256sum -c --quiet

# The repository lists several versions; take the newest.
read -r version file sum < <(awk -v RS= '{v=f=s=""; n=split($0,l,"\n")
  for(i=1;i<=n;i++){split(l[i],k," "); if(k[1]=="Version:")v=k[2]; if(k[1]=="Filename:")f=k[2]; if(k[1]=="SHA256:")s=k[2]}
  if($0 ~ /(^|\n)Package: chrome-remote-desktop(\n|$)/) print v,f,s}' "$work/Packages" | sort -V | tail -1)
# These values end up in a URL and in rpmbuild macros, so accept only what we expect.
[[ $version =~ ^[0-9][0-9.]*$ && $file =~ ^pool/[A-Za-z0-9./_+~-]+\.deb$ && $sum =~ ^[0-9a-f]{64}$ ]] \
  || { echo "unexpected package data: $version $file" >&2; exit 1; }
get crd.deb "$repo/$file"
echo "$sum  $work/crd.deb" | sha256sum -c --quiet

# A .deb is an ar archive; the files to install are in its data.tar.
mkdir -p "$work/SOURCES" "$work/x" "$here/dist"
(cd "$work/x" && ar x ../crd.deb && mkdir root && tar -xf data.tar.* -C root)
mv "$work/x/root" "$work/SOURCES/root"
cp "$here/chrome-remote-desktop.pam" "$work/SOURCES/"
rpmbuild -bb --quiet --define "_topdir $work" --define "crd_version $version" \
  "$here/chrome-remote-desktop.spec" >&2
cp "$work"/RPMS/x86_64/*.rpm "$here/dist/"
ls "$here/dist/chrome-remote-desktop-$version-"*.rpm
