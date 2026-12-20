# Package management observations

## Observed system

On 20 December 2026, the investigated QIDI Q2 ran SoC package `QD_Q2_SOC_01.01.03.04_20261123_Release_NA` (Debian 11, ARM64). It was a locally modified audit printer, not a pristine factory image.

Several characteristics of the underlying system were observed:

- Numerous development packages, headers, compilers and other integration tools were present.
- The configured `bullseye-backports` repository returned HTTP 404. Other configured sources provided indexes but some indexed package files could not be downloaded.
- Xorg packages were held at the older `2:1.20.11-1+deb11u10` version; matching Xvfb was no longer offered by the active mirrors. A Python 3.9 venv installation also needed a historical matching package to avoid changing the existing Python runtime.
- Proprietary QIDI applications may have dependencies that are not declared in the Debian package database. APT's automatically installed/removable designation is not evidence that a package is unnecessary to a printer function.
- The local APT archive cache (`/var/cache/apt/archives/`) contained 167 DEB files in the observed post-maintenance snapshot, including historical package versions and some of the subsequently installed dependencies. It did not contain every required package.

In the course of the audit, an operator ran `apt autoremove` independently. It removed 84 packages (reported disk-space reduction: 155 MB). A subsequent blanket upgrade was aborted at the confirmation prompt. Read-only ELF dependency checks and functional tests of NumPy, SciPy, OpenCV and Pillow did not establish a missing system dependency; later service and boot checks passed. This does **not** establish that the removed packages are all unnecessary, and the cleanup is not a recommended or supported maintenance procedure.

## Examples of development and integration packages

The following lists are evidence of the development-oriented contents of the observed system, not a deletion list. A package can be needed to rebuild a Klipper component, load a module, update firmware, perform diagnostics or recover a printer even when ordinary printing does not currently use it.

### Confirmed installed before the incidental cleanup

These package names were recorded in the actual APT removal transaction and are likely development, build or documentation artifacts by their usual purpose. Their particular role in QIDI's build and maintenance processes has not been independently established.

| Group | Package names |
|---|---|
| Compilation, source and package tooling | `g++-10`, `patch`, `dctrl-tools`, `git-man`, `icu-devtools`, `libglib2.0-dev-bin` |
| Font, text and image development | `libfreetype-dev`, `libfreetype6-dev`, `libfribidi-dev`, `libgraphite2-dev`, `libicu-dev`, `libpng-dev`, `libpixman-1-dev` |
| OpenGL/EGL and display development | `libegl-dev`, `libegl1-mesa-dev`, `libepoxy-dev`, `libgl-dev`, `libgles-dev`, `libglvnd-dev`, `libglx-dev`, `libopengl-dev` |
| X11/XCB development | `libx11-dev`, `libxau-dev`, `libxcb1-dev`, `libxcb-render0-dev`, `libxcb-shm0-dev`, `libxcomposite-dev`, `libxcursor-dev`, `libxdamage-dev`, `libxdmcp-dev`, `libxext-dev`, `libxfixes-dev`, `libxi-dev`, `libxinerama-dev`, `libxkbcommon-dev`, `libxrandr-dev`, `libxrender-dev`, `libxtst-dev`, `libice-dev`, `libsm-dev` |
| Display protocols and build infrastructure | `libwayland-dev`, `libwayland-bin`, `wayland-protocols`, `x11proto-dev`, `x11proto-input-dev`, `x11proto-xext-dev`, `x11proto-xinerama-dev`, `x11proto-randr-dev`, `x11proto-record-dev`, `xtrans-dev`, `xorg-sgml-doctools` |
| System and utility development | `libblkid-dev`, `libbrotli-dev`, `libmount-dev`, `libpcre2-dev`, `libpcre3-dev`, `libpthread-stubs0-dev`, `libselinux1-dev`, `libsepol1-dev`, `uuid-dev` |

The same removal transaction also included runtime packages, for example `libgles1`, `libgles2`, `libopengl0`, `libi2c0`, `libdbus-glib-1-2`, `libharfbuzz-gobject0`, `libharfbuzz-icu0` and `libperl5.32`. These must not be classified as development leftovers merely because APT selected them for removal. Their optional runtime use remains uncertain.

### Additional development-related files in the APT archive cache

The following are examples of package names found as cached DEB files. A cached archive alone does not establish that the package is (or was) installed, nor that it was included in the original vendor image.

| Group | Cached package names |
|---|---|
| Native compilation and packaging | `build-essential`, `gcc`, `gcc-10`, `g++`, `g++-10`, `make`, `binutils`, `binutils-aarch64-linux-gnu`, `dpkg-dev`, `dkms`, `libgcc-10-dev`, `libstdc++-10-dev` |
| MCU development and firmware update tooling | `gcc-arm-none-eabi`, `binutils-arm-none-eabi`, `libnewlib-arm-none-eabi`, `libnewlib-dev`, `gcc-avr`, `binutils-avr`, `avr-libc`, `avrdude`, `dfu-util`, `stm32flash` |
| C/C++ and integration headers | `libboost-dev`, `libboost1.74-dev`, `libboost-filesystem-dev`, `libboost-filesystem1.74-dev`, `libboost-system1.74-dev`, `libevent-dev`, `libfmt-dev`, `libjpeg-dev`, `libjpeg62-turbo-dev`, `liblmdb-dev`, `libncurses-dev`, `libsodium-dev`, `libspdlog-dev`, `libusb-1.0-0-dev`, `libusb-dev` |
| Python build and environment tooling | `python3-dev`, `python3.9-dev`, `libpython3-dev`, `libpython3.9-dev`, `python3-pip`, `python3-setuptools`, `python3-virtualenv`, `python3-wheel` |

In particular, MCU flashing and compiler tools may be needed for vendor updates, Klipper MCU builds or recovery; the cache is not proof of dead code.

## Maintenance recommendations

- Avoid indiscriminate `apt autoremove`, `apt upgrade` and `apt full-upgrade` operations. Refreshing APT metadata with `apt update` is not itself a package upgrade, but a new index can lose access to versions matching the firmware.
- Do not clean the APT package cache without creating an external copy first. Preserve an installed-package inventory, package versions, held-package state and APT configuration alongside private off-device backups.
- Simulate each targeted package installation, inspect the exact proposed changes, and stop if it would replace or remove existing packages unexpectedly.
- Preserve the original package versions where compatibility is uncertain. Do not remove holds just to satisfy unrelated dependencies. This compatibility choice is not a security guarantee: older versions may contain known vulnerabilities.
- Use signed Debian repositories or Debian Snapshot archives for historical packages and verify downloaded package hashes against authenticated metadata.
- Never expose the printer's management interfaces directly to the Internet or assume an APT operation is safe solely because it succeeds.

The package cache is valuable for recovery, but it does not contain every installed package and is not a substitute for a complete system backup.

## Assessment

These observations are consistent with an incrementally customized Debian system that retains elements of its development and integration environment, rather than a minimal, reproducibly maintained production image. They do not prove how QIDI builds or deploys its firmware; the original build process has not been independently verified.

This is primarily a maintainability and reproducibility concern, not necessarily a functional defect. There is no recommendation to remove any of the listed packages or to perform a blanket upgrade.
