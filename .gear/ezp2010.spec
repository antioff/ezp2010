# ezp2010.spec - command line tool for the EZP2010 SPI flash programmer,
# packaged for ALT Linux p11 (AltLinux).
#
# NOTE (ASCII header): rpmbuild in ALT checks the beginning of a spec file
# and refuses it ("does not appear to be a specfile") when it contains
# non-ASCII bytes. This English header is therefore kept longer than 1 KiB
# and all detailed comments in Russian follow below it. Do not shorten it
# and do not put Russian text above the line of dashes.
#
# Package summary: ezp is an open source command line tool (Rust) for
# the EZP2010 USB programmer of SPI flash and EEPROM chips (24/25/93
# series): it shows programmer info, detects the chip, reads, writes
# and erases it. The vendor software is Windows only. Typical use:
# dump and reflash BIOS chips of motherboards, dashboards and routers.
#
# Upstream: https://github.com/hsorbo/ezp2010 (GPL-2.0).
# The gear repo is a clone of upstream; branch afalina starts at the
# upstream tag and adds only .gear/, README-AFALINA.md and
# update-sources.sh. The tar rule packs the upstream tag; our source
# changes live in .gear/ezp2010-0.1-alt-*.patch. The window (ezp-gui,
# Python and PyQt6) is ours and runs the ezp command for every operation.
#
# Build: ~/aflinux/git/RPM/build-gear.sh ezp2010 (hasher p11).
# Update: ./update-sources.sh [-c] (merges the newest upstream tag, sets
# Version and Release, adds a changelog entry, tags the commit).
# Maintainer notes: README-AFALINA.md in this repository.
# -------------------------------------------------------------------------
# Пакет ezp2010: программа ezp для программатора EZP2010 (SPI Flash,
# EEPROM 24/25/93): info, detect, read, write, erase. Примеры:
#   ezp info
#   ezp detect
#   ezp read --type=W25Q64 bios.bin
#   ezp write --type=W25Q64 bios.bin
# Список микросхем: ezp list. Доступ к USB: от root или правило udev
# (ставится этим пакетом, группа uucp, как у других программаторов).
#
# Крейты Rust: vendor/ (cargo vendor) и Cargo.lock в git. Встроенный в
# крейт libusb1-sys исходник libusb удалён: собирается с системной
# libusb-1.0 (pkg-config); контрольные суммы vendor пересчитывает
# cargo-vendor-checksum.

Name: ezp2010
Version: 0.1
Release: alt3
Summary: Command line tool for the EZP2010 SPI flash programmer
License: GPL-2.0
Group: Development/Other
Url: https://github.com/hsorbo/ezp2010
Packager: antioff <nobody@altlinux.org>

Source0: %name-%version.tar
Source1: vendor.tar
Source2: Cargo.lock
Source3: fake-ezp2010.c
Source4: check-ezp.sh
Source5: ezp-gui
Source6: check-gui.py
Source7: ezp-gui.desktop
Source8: ezp2010.svg
Source9: ezp2010-48.png
Source10: ezp2010-128.png
Patch0: ezp2010-0.1-alt-fixes.patch
Patch1: ezp2010-0.1-alt-gui-support.patch

BuildRequires(pre): rpm-build-rust rpm-build-python3
BuildRequires: rust-cargo cargo-vendor-checksum pkg-config libusb-devel
# для прогона окна в %%check
BuildRequires: python3-module-PyQt6

Requires: python3-module-PyQt6 icon-theme-hicolor

%description
ezp reads, writes, erases and detects SPI flash and EEPROM chips with
the EZP2010 USB programmer. The vendor software is Windows only; this
is an open source replacement for Linux. The package also contains
ezp-gui, a window with a searchable list of supported chips (Russian).

%prep
%setup -a1
%patch0 -p1
%patch1 -p1
cp %SOURCE2 Cargo.lock
mkdir -p .cargo
cat > .cargo/config.toml <<EOF2
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF2
cargo-vendor-checksum --all

%build
cargo build %_smp_mflags --offline --release --locked

%install
install -pDm755 target/release/ezp %buildroot%_bindir/ezp
# окно и значок в меню
install -pDm755 %SOURCE5 %buildroot%_bindir/ezp-gui
install -pDm644 %SOURCE7 %buildroot%_desktopdir/ezp-gui.desktop
install -pDm644 %SOURCE8 %buildroot%_iconsdir/hicolor/scalable/apps/ezp2010.svg
install -pDm644 %SOURCE9 %buildroot%_iconsdir/hicolor/48x48/apps/ezp2010.png
install -pDm644 %SOURCE10 %buildroot%_iconsdir/hicolor/128x128/apps/ezp2010.png
# доступ к программатору EZP2010 (USB 10c4:f5a0) для группы uucp
mkdir -p %buildroot%_udevrulesdir
cat > %buildroot%_udevrulesdir/60-ezp2010.rules <<EOF2
SUBSYSTEM=="usb", ATTR{idVendor}=="10c4", ATTR{idProduct}=="f5a0", MODE="0660", GROUP="uucp", TAG+="uaccess"
EOF2

%check
# тесты upstream и прогон ezp на имитации программатора (LD_PRELOAD)
cargo test %_smp_mflags --offline --release --locked
gcc -shared -fPIC %optflags $(pkg-config --cflags libusb-1.0) -o fake-ezp2010.so %SOURCE3
sh %SOURCE4 target/release/ezp $PWD/fake-ezp2010.so
python3 %SOURCE6 %SOURCE5 target/release/ezp fake-ezp2010.so

%files
# README.md и roms.md в upstream появились после тега v0.1
%doc LICENSE
%_bindir/ezp
%_bindir/ezp-gui
%_desktopdir/ezp-gui.desktop
%_iconsdir/hicolor/*/apps/ezp2010.*
%_udevrulesdir/60-ezp2010.rules

%changelog
* Wed Dec 23 2026 antioff <nobody@altlinux.org> 0.1-alt3
- Added ezp-gui: a window with a list of supported chips, reading, writing,
  comparing and erasing, and a menu entry.
- ezp: list --tsv, read and write --progress.

* Wed Dec 23 2026 antioff <nobody@altlinux.org> 0.1-alt2
- Fixed timeouts of repeated runs: the USB configuration is not set again,
  a programmer that does not answer is reset once.
- Errors go to stderr with exit status 1 (were exit status 0).
- read: the output file is written only after a complete read.
- write: a file whose size differs from the chip size is refused.
- info: the programmer version is no longer cut by two characters.
- Added %%check with a simulated programmer.

* Sun Dec 20 2026 antioff <nobody@altlinux.org> 0.1-alt1
- Initial build for p11 (AltLinux) from upstream tag v0.1.
