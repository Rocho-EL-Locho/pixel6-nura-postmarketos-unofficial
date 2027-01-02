# Installing on your own Pixel 6

**As of 2027-01-02.** This guide sums up what was done on this project's Pixel 6. A second Pixel 6 was installed with it on
2027-01-02, from a Mac (Debian 13 in a virtual machine for steps 2 and 3, `fastboot` on macOS) and mostly with the finished
packages from [oriole-packages](https://github.com/Rocho-EL-Locho/oriole-packages) instead of building them; what was missing
then is added below. If a step does not work, please open an [issue](../../../issues); do not ask Nura or postmarketOS (reason: [README](../README.md)).

## Before you start

- Unlocking the bootloader and the installation **erase all data** on the phone; Android is gone afterwards (way back: the
  official factory image).
- Code and text were written largely by an AI. There is no warranty and no support from Nura, postmarketOS or Google.
- **Emergency calls have not been tested.** Do not rely on this phone for emergency calls.
- **With this guide the data is not encrypted.** Encryption with a PIN exists as the package `oriole-fde`, setting it up is not described here yet.
- **Never write the modem data:** the partitions `efs`, `efs_backup`, `modem_userdata` and `persist` hold the IMEI and the radio
  calibration and cannot be replaced. Back them up after the first boot (below) and never write to them.

## What you need

- a Google Pixel 6 (`oriole`) whose bootloader can be unlocked (Settings → Developer options → "OEM unlocking");
- a Linux PC with `fastboot` (Android platform-tools), [pmbootstrap](https://docs.postmarketos.org/pmbootstrap/), Python 3, numpy
  and `qemu-aarch64` (for `oriole-android-parts`), about 15 GB of free space;
- the official factory image `oriole-cp3a.261005.002.a1-factory-1257b58e.zip` (Android 17, October 2026) from
  [Google](https://developers.google.com/android/images#oriole) – download it yourself and accept Google's terms there.

## 1. Bring Android to the matching version

All parts are matched to this one Android version (bootloader, modem firmware, Google's files). Unlock the bootloader and flash
the factory image:

```sh
fastboot flashing unlock                      # confirm on the phone, erases everything
fastboot getvar current-slot                  # expected: a
unzip oriole-cp3a.261005.002.a1-factory-1257b58e.zip && cd oriole-cp3a.261005.002.a1
./flash-all.sh
```

If the current slot is `b`, go to slot a **before** `./flash-all.sh`, because the steps below use slot a. Give it the same
bootloader and radio first:

```sh
fastboot --slot=a flash bootloader bootloader-oriole-slider-17.0-15681480.img
fastboot --slot=a flash radio radio-oriole-g5123b-145971-260721-b-15910359.img
fastboot --set-active=a
fastboot reboot-bootloader
fastboot getvar current-slot                  # must be a now
```

**Never lock the bootloader again** unless the original Android is installed again.

## 2. Build Google's parts yourself

We may not distribute the firmware and the Android parts of the services. [oriole-android-parts](https://github.com/Rocho-EL-Locho/oriole-android-parts)
builds them on your PC from the factory image; Google's files do not leave your computer:

```sh
git clone https://github.com/Rocho-EL-Locho/oriole-android-parts && cd oriole-android-parts
./oriole-android-parts build --factory ~/Downloads/oriole-cp3a.261005.002.a1-factory-1257b58e.zip \
    --prebuilt https://github.com/Rocho-EL-Locho/oriole-android-parts/releases/download/v1.4.0/oriole-android-parts-prebuilt-1.4.0.tar.gz \
    --out ~/oriole-local
```

The result in `~/oriole-local` is a signed package repository with ten packages. **Do not share it**: it contains Google's
files.

## 3. Build the system

Set up pmbootstrap (device `google-oriole`, user interface Plasma Mobile, systemd edition of postmarketOS edge) and add our
recipes from [pmaports-oriole](https://github.com/Rocho-EL-Locho/pmaports-oriole) and the packages from step 2:

```sh
pmbootstrap init                              # google-oriole, plasma-mobile, systemd
git clone https://github.com/Rocho-EL-Locho/pmaports-oriole
pmaports-oriole/tools/install-into-pmaports.sh "$(pmbootstrap config aports)"
mkdir -p "$(pmbootstrap config work)/packages/edge/aarch64"
cp ~/oriole-local/aarch64/*.apk "$(pmbootstrap config work)/packages/edge/aarch64/"
pmbootstrap index
pmbootstrap install                           # asks for the password (the PIN on the phone)
pmbootstrap export
```

If `pmbootstrap init` asks for the audio package (`postmarketos-base-ui-audio-backend`), take **PulseAudio**
(`…-audio-backend-pulseaudio`). The default is PipeWire since December 2026, but the speaker tuning and the sound of calls of this
phone only exist for PulseAudio. That is why `oriole-audio` also requires it itself.

The device package does not pull in calls, cameras and fingerprint. Enter them when `pmbootstrap init` asks for extra packages:

```
oriole-modem,oriole-modem-android,oriole-camera,oriole-camera-android,oriole-fingerprint,oriole-fingerprint-android,firmware-google-oriole-haptics,plasma-camera
```

pmbootstrap builds the kernel, the device package, the services and the forks from the recipes; the first time this takes long
(mesa, kernel).

## 4. Put it on the phone

The bootloader starts postmarketOS only with verification switched off. For that the `vbmeta` from the factory image gets the
value 3 at byte 123 (verification off); `fastboot --disable-verification` does not work with current fastboot versions. Start the
phone into fastboot mode (power + volume down) and flash:

```sh
cp oriole-cp3a.261005.002.a1/vbmeta.img vbmeta-noverify.img
printf '\000\000\000\003' | dd of=vbmeta-noverify.img bs=1 seek=120 count=4 conv=notrunc
fastboot getvar current-slot                  # expected: a
fastboot flash vbmeta_a vbmeta-noverify.img
fastboot erase dtbo_a
pmbootstrap flasher flash_rootfs              # root file system to userdata
fastboot flash boot_a /tmp/postmarketOS-export/boot.img
fastboot flash vendor_boot_a /tmp/postmarketOS-export/vendor_boot.img
fastboot reboot
```

If you flash the root file system with `fastboot` directly, for example from a Mac, and it stops with `Failed reading from
userdata`, convert the image to the sparse format first (`img2simg` is in the Debian package `android-sdk-libsparse-utils`):

```sh
img2simg google-oriole.img google-oriole.sparse.img 4096
fastboot flash userdata google-oriole.sparse.img
```

After every `pmbootstrap install` the root file system **and** the kernel go onto the phone together, because the partition
IDs change.

## 5. After the first boot

Over USB the phone is reachable at `172.16.42.1` (`ssh <user>@172.16.42.1`). First back up the modem data to the PC and keep it
safe:

```sh
ssh -t <user>@172.16.42.1 'umask 077; mkdir -p modem-backup && cd modem-backup &&
  for p in efs efs_backup modem_userdata persist; do sudo dd if=/dev/disk/by-partlabel/$p of=$p.img || exit 1; done &&
  sudo chown $(id -u) *.img; sha256sum *.img > SHA256SUMS'
scp -r <user>@172.16.42.1:modem-backup .
cd modem-backup && sha256sum -c SHA256SUMS    # on a Mac: shasum -a 256 -c SHA256SUMS
```

All four must say `OK`; then delete the folder on the phone. Do not write the output of `ssh -t … dd` straight into a file: the
terminal changes line endings and mixes in the password prompt, which damages the copy.

The services for exposure and phase-detection autofocus only accept members of the group `video`, and the installation does not
add your user to it. Without it the camera app logs `No gcam AE service at /run/gcam-ae.sock: Permission denied`. On the phone:

```sh
sudo addgroup <user> video                    # then restart the phone
```

The autofocus calibration of the main camera reads the values from your phone's OIS chip once at the first boot
(`oriole-gn1-calibrate.service`); afterwards it is in `/etc/libcamera/ipa/softisp/s5kgn1.yaml`.

## 6. Updates

Add our public package repository [oriole-packages](https://github.com/Rocho-EL-Locho/oriole-packages) (instructions there) and copy the repository from
step 2 to the phone as `@oriole-local` (instructions in `oriole-android-parts`). Then always update with:

```sh
sudo oriole-upgrade --check                   # look at the plan
sudo oriole-upgrade                           # upgrade
```

`oriole-upgrade` downloads everything before it changes anything and writes a new kernel into the other A/B slot; if it does not
boot, the bootloader falls back to the old one. So **never update the kernel with a plain `apk upgrade`**.

**All other packages are put back by `sudo oriole-upgrade --rollback`**, reboot afterwards. This works from `oriole-system` 1.9.0 on and only for updates made with 1.9.0 or newer.

For kernel updates to go into the second slot, slot b needs the same firmware and vbmeta as slot a once (in fastboot mode, from
the folder of the factory image):

```sh
fastboot flash --slot=b bootloader bootloader-oriole-slider-17.0-15681480.img
fastboot flash --slot=b radio radio-oriole-g5123b-145971-260721-b-15910359.img
unzip -o image-oriole-cp3a.261005.002.a1.zip pvmfw.img vbmeta_system.img vbmeta_vendor.img
for p in pvmfw vbmeta_system vbmeta_vendor; do fastboot flash --slot=b $p $p.img; done
fastboot flash vbmeta_b ../vbmeta-noverify.img
fastboot erase dtbo_b
fastboot flash boot_b /tmp/postmarketOS-export/boot.img
fastboot flash vendor_boot_b /tmp/postmarketOS-export/vendor_boot.img
```

`sudo oriole-kernel-update --status` shows the state of both slots.

## Back to Android

`./flash-all.sh` from the factory image restores Android (erases everything). Only after that may the bootloader be locked
again.
