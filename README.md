# Pixel 6 with postmarketOS (Nura)

Linux instead of Android on the Google Pixel 6 (`google-oriole`, Tensor gs101), based on [Nura](https://nura.eco), formerly postmarketOS. The goal is a phone for everyday use that behaves as it does under Android.

**As of 31 December 2026:** calls, text messages, mobile data, Wi-Fi, cameras, sound, GPS and fingerprint work, the storage can be encrypted, and in deep sleep the phone needs about as little power as under Android. It is not ready to be your only phone: emergency calls are untested, and there are no calls without LTE.

**[Install](docs/install.md)** · **[Build it yourself](docs/building.md)** · **[What works?](#what-works)** · **[What is missing?](#what-is-missing)** · **[Changelog](https://github.com/Rocho-EL-Locho/pmaports-oriole/blob/main/CHANGELOG.md)** · **[Report a bug](#report-a-bug)**

> [!WARNING]
> **Emergency calls have never been tested. Do not rely on this phone for them.** Installing erases all data, and everything is at your own risk. Read the [warnings](docs/building.md#warnings) first.

> [!IMPORTANT]
> **Report bugs and ask questions only [here](../../issues), never at Nura or postmarketOS.** Code and texts were written largely with AI (Claude), and Nura [does not accept AI-generated contributions](https://docs.nura.eco/policies-and-processes/development/ai-policy.html). So do not submit anything from here to them, not even in parts or rewritten, and do not ask them for help with this project. This is not an official project of Nura, postmarketOS or Google.

## What works?

Kernel r340 (Linux 7.3.11), device package r74. ✅ works · 🟡 works in part or is hardly tested · ❌ does not work

### Basics

| | Area | What works today |
|---|---|---|
| ✅ | Booting | from internal storage, with a single PIN prompt up to the home screen |
| ✅ | User interface | Plasma Mobile or Phosh, with touch and on-screen keyboard |
| ✅ | Gestures | back gesture from the edge, swipes on the home screen, power key twice for the camera (Plasma Mobile) |
| ✅ | Display and graphics | 90 Hz, screen rotation, full GPU acceleration; automatic brightness under Plasma Mobile |
| 🟡 | Encryption | the whole storage, with a PIN at boot; the security chip slows down wrong PINs as on Android. In use on the phone of this project, **the [installation guide](docs/install.md) does not set it up yet** |
| ✅ | Fingerprint | enrol in the settings, unlock the screen with it |
| ✅ | Updates | `oriole-upgrade` updates the system and can undo it; a new kernel goes into the second boot slot, the old one stays as a fallback |

### Phone and radio

| | Area | What works today |
|---|---|---|
| ✅ | Calls | over LTE (VoLTE), also from deep sleep; earpiece, loudspeaker and volume keys. **No calls without LTE** |
| ⚠️ | **Emergency calls** | **never tested** |
| ✅ | Mobile data and SMS | LTE with eSIM, switches between Wi-Fi and mobile data by itself, messages wake the phone |
| ✅ | Wi-Fi | with WPA3, stays connected while asleep, restarts by itself after the chip crashes |
| ✅ | Wi-Fi hotspot | next to a Wi-Fi connection or over mobile data, WPA2 and WPA3; switches off after 10 minutes without a device |
| ✅ | GPS | in under a minute at a window, with assistance data from the network |
| 🟡 | Bluetooth | pairing, music and calls tested with a laptop, not yet with real headsets and keyboards |
| 🟡 | NFC | cards are detected; reading and writing NFC stickers is built in but untested. Paying does not work |
| 🟡 | Warning messages | cell broadcast (DE-Alert) is built in, no real warning received yet |

### Camera, sound and sensors

| | Area | What works today |
|---|---|---|
| ✅ | Cameras | main, ultra-wide and front camera, fast autofocus, image stabilizer, flash; tap to focus |
| ✅ | Videos | play and record 1080p with the chip's video codec; AV1 only on the processor |
| ✅ | Sound | stereo speakers with Android's sound tuning, all three microphones |
| ✅ | Vibration, flashlight, thermal control | as in Android |
| ✅ | Proximity sensor | the screen turns off at the ear during calls and back on afterwards |
| ❌ | Compass | does not show a direction yet |

### Battery and connections

| | Area | What works today |
|---|---|---|
| ✅ | Battery | in deep sleep about 12 mA without the modem like on Android, about 24 mA with mobile data and Wi-Fi; correct charge level |
| 🟡 | Charging | works, also while powered off with a charging screen; charge limit of 80 % available. Fast charging and different chargers not tested yet, wireless not yet |
| 🟡 | USB-C devices | the phone supplies 5 V and can act as USB host; headphones and sticks not tested yet |

## What is new

- **31 Dec 2026:** NFC detects cards (kernel r340). Tap to focus, power key twice for the camera, swipes on the home screen no longer get lost.
- **24 Dec 2026:** Wi-Fi hotspot, image stabilizer and flash, a camera that needs less power, charge limit, protection against heat.
- **22 Dec 2026:** the chip's video codec, WPA3, warning messages, calls from deep sleep, updates that can be undone.
- **20 Dec 2026:** encryption as on Android.

Everything that is finished, with dates and evidence: [What is done](docs/done.md).

## What is missing?

| Topic | Issue |
|---|---|
| Check emergency calls | [#11](../../issues/11) |
| Calls without LTE (2G, Wi-Fi calling), roaming, SIM card slot, second call | [#38](../../issues/38), [#37](../../issues/37), [#41](../../issues/41) |
| Tests with real chargers, USB-C devices and headsets | [#4](../../issues/4), [#5](../../issues/5), [#6](../../issues/6) |
| Contacts, calendar, internet and video calls | [#40](../../issues/40), [#43](../../issues/43) |
| NFC stickers, wireless charging, Android apps | [#45](../../issues/45), [#17](../../issues/17), [#8](../../issues/8) |

All open tasks are in the [issues](../../issues) and on the [board](https://github.com/users/Rocho-EL-Locho/projects/2). `status: now` is being worked on, `status: next` follows, `status: later` has no date. What has to be finished before this can be your only phone is collected in the milestone [Daily driver](../../milestone/1).

**Not planned:**

| Topic | Reason |
|---|---|
| Always-on display | A lot of work, and Phosh has no suitable screen for it ([groundwork, section 5](docs/vorarbeit/2026-11-24-kleine-posten.md)) |
| MMS | According to press reports the carriers in Germany have switched the service off, the last ones around 1 July 2026. Our attempt after that got no answer from the MMS server ([investigation](docs/telefonie/2026-12-22-mms.md)) |
| Image processor of the Tensor chip (ISP) | How to program it is not documented anywhere. The cameras use libcamera and the GPU instead ([investigation](docs/kamera/2026-10-20-isp-spike.md)) |

## Components

Every part has its own repository with releases and a changelog. The finished packages come from [oriole-packages](https://github.com/Rocho-EL-Locho/oriole-packages), their build recipes are in [pmaports-oriole](https://github.com/Rocho-EL-Locho/pmaports-oriole).

| Area | Repositories |
|---|---|
| Kernel and drivers | [linux-gs101](https://github.com/Rocho-EL-Locho/linux-gs101), [bcmdhd-gs101](https://github.com/Rocho-EL-Locho/bcmdhd-gs101) (Wi-Fi), [cpif-gs101](https://github.com/Rocho-EL-Locho/cpif-gs101) (modem) |
| System | [oriole-system](https://github.com/Rocho-EL-Locho/oriole-system) (sleep, updates, hotspot, NFC), [oriole-fde](https://github.com/Rocho-EL-Locho/oriole-fde) (encryption), [oriole-android-parts](https://github.com/Rocho-EL-Locho/oriole-android-parts) (get Google's files from the factory image) |
| User interface | [oriole-plasma](https://github.com/Rocho-EL-Locho/oriole-plasma), [oriole-phosh](https://github.com/Rocho-EL-Locho/oriole-phosh), [plasma-mobile-back-gesture](https://github.com/Rocho-EL-Locho/plasma-mobile-back-gesture) |
| Telephony, sound, GPS | [oriole-modem](https://github.com/Rocho-EL-Locho/oriole-modem), [oriole-audio](https://github.com/Rocho-EL-Locho/oriole-audio), [oriole-gnss](https://github.com/Rocho-EL-Locho/oriole-gnss) |
| Camera, sensors, fingerprint | [libcamera-gs101](https://github.com/Rocho-EL-Locho/libcamera-gs101), [oriole-camera](https://github.com/Rocho-EL-Locho/oriole-camera), [oriole-sensors](https://github.com/Rocho-EL-Locho/oriole-sensors), [oriole-fingerprint](https://github.com/Rocho-EL-Locho/oriole-fingerprint) |

## Report a bug

Please open an [issue](../../issues), in English or German, with:

- kernel and package versions (`uname -v`, `apk list -I | grep oriole`)
- what you did and what happened
- the matching part of `journalctl -b`

**Remove personal data first**, for example phone numbers, IMEI, serial number, Wi-Fi names and location.

## Credits

- [pixel6-mainline-nura](https://github.com/TheNoswad/pixel6-mainline-nura) by TheNoswad (GPL-3.0): call control over LTE and the in-call audio in [oriole-modem](https://github.com/Rocho-EL-Locho/oriole-modem) build on it.
- [mesa-gs101](https://github.com/m8l8th814n-eng/mesa-gs101) by M8: the model for our support of the GPU (Mali-G78) in the kernel and in Mesa. [gs101-mainline](https://github.com/m8l8th814n-eng/gs101-mainline), also by M8, served as a comparison for the display.
- Kristian Brox, Tim auf der Landwehr and Luca Weiss: changes to the NFC driver (`st-nci`) for the NFC chip.
- [Nura/postmarketOS](https://nura.eco), [Alpine Linux](https://alpinelinux.org) and everyone working on support for Google Tensor in the Linux kernel: the foundation of this project.
- Google and Samsung: the open kernel sources that many of the drivers come from.

Licences: [Building](docs/building.md#licences).

## Documentation

Most of the documents below were written in German.

Only this page, [Install](docs/install.md), [Build it yourself](docs/building.md), [What is done](docs/done.md) and the commit messages are in English.

| File | Content |
|---|---|
| [docs/status.md](docs/status.md) | History with findings, causes and kernel versions |
| [docs/offene-tests.md](docs/offene-tests.md) | Checklist of tests on the device |
| [logbuch.md](logbuch.md) | Log of every attempt on the device |
| [CLAUDE.md](CLAUDE.md) | Current state of the device, facts, pitfalls, emergency switches and working rules |
| [docs/superpowers/](docs/superpowers/) | Specs and plans of the individual phases |
| [docs/vorarbeit/](docs/vorarbeit/) | Analyses of topics that are still open |
| [patches/pmaports/](patches/pmaports/) | All changes to postmarketOS as patches |
| [.claude/skills/](.claude/skills/) | Guides for flashing, SSH, the user interface and going back to Android |
