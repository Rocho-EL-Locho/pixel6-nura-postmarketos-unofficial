# Building, missing files and licences

**Report bugs and ask questions only in the issues of this repository, never at Nura or postmarketOS** (reason: [README](../README.md)).

## Layout

- `patches/pmaports/`: all changes to [pmaports](https://gitlab.postmarketos.org/postmarketOS/pmaports) in order. Apply them to commit
  `ec98dddc8d525c874603a8e91ae6113d2b0c66d1` with `git am patches/pmaports/*.patch`. The kernel patches end up in
  `device/testing/linux-postmarketos-gs101/`.
- `cpif/`: Google's modem driver, adapted. `tools/`, `scripts/`: tools, services and measurement scripts.
- `docs/`, `logbuch.md`: findings, plans and the history of all attempts.

After applying the patches the checksums in the `APKBUILD` files do not match, because files from third parties are missing (see below).
Add those files first, then run `pmbootstrap checksum <package>` for each package, then `pmbootstrap build --arch aarch64 <package>`.

## What is missing

**Files from Google, Broadcom and Cirrus** may not be published here. They come from the
[official factory image](https://developers.google.com/android/images) `CP3A.261005.002.A1` for oriole, partition `vendor`. The top of each
`APKBUILD` says where its files come from.

| Package | Missing |
|---|---|
| `firmware-google-oriole-{audio,bt,haptics,sensors,wlan}` | firmware and settings |
| `gnss-google-oriole` | `android-gnss-root.tar.gz`, `dummy.pol` (`scripts/export-gnss.sh`) |
| `gcam-google-oriole` | `gcam-oriole.tar.gz` (`scripts/export-gcam.sh`) |
| `modem-google-oriole` | `android-modem-root.tar.gz`, `props.vorgabe` (`tools/modem/umgebung-bauen.sh`, `scripts/export-modem.sh`) |
| `temp/libcamera` | camera tuning `imx355.yaml`, `imx386.yaml`, `s5kgn1.yaml` (`tools/lyric-tuning/`) |

**Free files that can be generated:** `cpif-oriole.tar.gz` from `cpif/` (`scripts/export-cpif.sh`) and `bcmdhd4389-3c27c64d.tar.gz` from Google's
repository `kernel/google-modules/wlan/bcmdhd/bcm4389`, commit `3c27c64d` (`scripts/export-bcmdhd.sh`).

**Raw logs** (`*.log` and similar) and details about individual devices and networks were removed from the history or replaced. Some
references in the texts therefore lead nowhere.

## Warnings

- Unlocking the bootloader and installing erase all data on the phone.
- Back up the modem data (`efs`, `efs_backup`, `modem_userdata`, `persist`) first and never write to it. It contains the IMEI and the radio
  calibration and cannot be replaced.
- Never lock the bootloader unless the original Android is installed.
- Emergency calls have never been tested.

## Licences

- Kernel patches, kernel modules and `cpif/`: GPL-2.0-only unless a file says otherwise. Much of it is taken from Google's and Samsung's
  GPL sources for Android.
- Our other scripts and programs: GPL-3.0-or-later unless a file says otherwise.
- Changes to existing packages and programs: licence of the respective project.
- Call control (`tools/modem/ims.py`) and call audio build on
  [pixel6-mainline-nura](https://github.com/TheNoswad/pixel6-mainline-nura) by TheNoswad (GPL-3.0-or-later).

The licence texts are in [LICENSES/](../LICENSES/).
