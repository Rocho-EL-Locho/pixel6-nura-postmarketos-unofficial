# Pixel 6 with postmarketOS (Nura)

Linux instead of Android on the Google Pixel 6 (`google-oriole`, Tensor gs101), based on [Nura](https://nura.eco), formerly known as postmarketOS. The goal is a phone for daily use that behaves the way it does under Android.

**It works:** The Pixel 6 boots into Linux on its own, has a touch user interface, Wi-Fi and mobile data, takes photos, plays sound, sends text messages and made its first phone call on 16 December 2026. Asleep it needs about as little power as under Android. The project started on 12 October 2026 and has reached kernel package r313. It is still too early to use it as your only phone, mostly because of telephony.

> [!IMPORTANT]
> **Please report bugs and ask questions only here: [issues of this repository](../../issues). Never at Nura or postmarketOS.**
>
> Most of the code and text was written with AI (Claude). Nura [forbids AI-generated contributions](https://docs.nura.eco/policies-and-processes/development/ai-policy.html). Please respect that:
> - do not submit anything from here to them, not even in part or rewritten
> - do not ask for help with this project there, neither in the issue tracker nor in chat
> - report bugs here first, even if you are not sure where they come from
>
> This is not an official project of Nura, postmarketOS or Google.

> [!WARNING]
> **The rest of the documentation is entirely in German.** Only this page, the [build guide](docs/building.md) and the commit messages are in English. Everything else in `docs/`, the logbook, `CLAUDE.md` and most code comments are in German. Issues are welcome in English or German.

> [!WARNING]
> **Emergency calls have never been tested. Do not rely on this phone for them.** Everything is at your own risk: installing erases all data, and some of the tools access the hardware directly. Read the warnings in the [build guide](docs/building.md#warnings) before your first attempt.

## How far is it?

As of 17 December 2026, kernel r313, device package r57. ✅ works · 🟡 works partly or hardly tested · ❌ does not work

| | Area | What works today |
|---|---|---|
| ✅ | Booting | boots from internal storage, on the mobile network after about 48 seconds |
| ✅ | User interface | Phosh or Plasma Mobile, touch, on-screen keyboard; Android's back gesture under Plasma Mobile |
| ✅ | Display | 90 Hz, saves power when idle, screen rotation; automatic brightness under Plasma Mobile |
| ✅ | Graphics | full GPU acceleration, up to 848 MHz |
| ✅ | Wi-Fi | connects by itself, stays connected during sleep, messages wake the phone |
| ✅ | Mobile data and SMS | LTE with an eSIM, IPv4 and IPv6, switches between Wi-Fi and mobile data by itself |
| ✅ | Battery | deep sleep at about 12 mA as in Android (measured without the modem), correct battery level |
| ✅ | Cameras | main, ultra-wide and front camera; the main camera focuses in about 0.4 seconds |
| ✅ | Sound | stereo speakers with Android's sound tuning and factory calibration, all three microphones |
| ✅ | Vibration, flashlight, thermal control | as in Android |
| 🟡 | Calls | VoLTE calls work, so do earpiece and microphone. The speakerphone is too quiet, the volume cannot be adjusted, incoming calls are untested |
| 🟡 | GPS | finds its position at a window in less than a minute, not tested outdoors yet |
| 🟡 | Bluetooth | pairing works, headphones and keyboards not tested yet |
| 🟡 | Charging | works, fast charging and different chargers not tested yet |
| ❌ | Proximity sensor | the screen stays on during calls |
| ❌ | Headphones and devices on the USB-C port | no power supply for connected devices yet |
| ❌ | Fingerprint, NFC | not planned |
| ⚠️ | **Emergency calls** | **never tested** |

What comes next is in the [roadmap](#to-do), everything finished is listed with dates and references under [Done](#done).

## Where to find what

| I want to … | Go to |
|---|---|
| see what comes next | [Roadmap: to do](#to-do) |
| see what is finished | [Done](#done) |
| build it myself | [Building, missing files and licences](docs/building.md) |
| read about a topic in detail | [Documentation](#documentation) |
| follow the history | [docs/status.md](docs/status.md) and [logbuch.md](logbuch.md) |
| report a bug | [Issues](../../issues) |

An issue should contain the kernel and package versions (`uname -v`, `apk list -I | grep oriole`), what you did, what happened and the relevant part of `journalctl -b`. **Remove personal data first**, such as phone numbers, IMEI, serial number, Wi-Fi names and locations.

# Roadmap

## To do

### Still missing for daily use

- [ ] **Make the speaker louder during calls:** It was far too quiet. Since 2026-12-17 it gets Android's sound tuning for calls, a test call is still pending. Android's volume control is still missing: [status](docs/telefonie/2026-12-16-modem-dienst.md#anrufe).
- [ ] **Call volume:** The volume keys do not affect calls yet.
- [ ] **Turn off the screen at the ear:** It stays on during calls because the proximity sensor is not connected yet.
- [ ] **Calls:** Network, mobile data and SMS have been starting on their own since 2026-12-16, VoLTE calls can be placed, and the first real call worked. Still missing are incoming calls, ear detection and emergency calls: [status and open points](docs/telefonie/2026-12-16-modem-dienst.md). Another project got calls working with this modem earlier: [comparison](docs/telefonie/2026-12-16-vergleich-pixel6-mainline-nura.md).
- [ ] **Battery life with the modem on:** Measure a whole night, push messages during sleep without Wi-Fi.
- [ ] **Proximity sensor:** It delivers values but is not connected to the user interface. It is mostly needed for calls: [protocol, tool and measurements](docs/e/2026-12-15-sensoren-usf-protokoll.md), [step-by-step plan](docs/vorarbeit/2026-11-24-usf-registry-sensoren.md).
- [ ] **Charging on any charger:** Added on 2026-12-16: USB-A cables, fast charging at 9 V, limits by battery temperature and a full 100 % instead of 85 %. Checked on a laptop, the test with chargers is still open: [description and results](docs/e/2026-12-16-laden-wie-android.md), [test list](docs/offene-tests.md). Wireless charging has not been looked at.
- [ ] **Powering off while plugged in:** The phone starts again by itself after about 30 seconds. Android only shows a charging screen in this case: [plan, section f.1](docs/vorarbeit/2026-11-24-usb-bc12-hsi0-rest.md).
- [ ] **Headphones and USB devices on the USB-C port:** The device tree lacks the 5 V supply for connected devices: [report, section Audio](docs/e/2026-10-18-e-spike.md).

### Finishing what is there

**Sound and vibration**
- [ ] Speakers: swap the channels in landscape, boost limits like Android: [description, section “Offen”](docs/e/2026-12-17-lautsprecher-waves.md#offen)
- [ ] Microphone: close the short gap at the start of a recording, clarify Android's tuning 62: [plan](docs/e/2026-12-15-mikrofon-plan.md)
- [ ] Secure the device node `/dev/aoc`, so far any program can open it: [groundwork, section 2](docs/vorarbeit/2026-11-24-kleine-posten.md)
- [ ] Vibration: adjustable strength and factory calibration of the motor: [groundwork, section 1](docs/vorarbeit/2026-11-24-kleine-posten.md)

**Camera**
- [ ] Autofocus of the main camera with Android's thresholds, optical image stabilisation, noise measurement in daylight: [ledger K.6](docs/kamera/k6/2026-10-25-k6-ledger.md)
- [ ] Remaining exposure work (Delta-Y, smoothing) and comparison with a newer Pixel: [ledger K.5](docs/kamera/2026-10-24-k5a-ledger.md)
- [ ] Flash for photos: [groundwork, section 3](docs/vorarbeit/2026-11-24-kleine-posten.md)
- [ ] Minor findings M1 to M7 from the review of the camera driver: [ledger K.4](docs/kamera/2026-10-20-k4-ledger.md)

**Wireless**
- [ ] Bluetooth: really power down the chip when it is off, sleep behaviour as in Android, audio for hands-free calls: [plan](docs/vorarbeit/2026-11-24-bluetooth-stromsparen.md)
- [ ] Wi-Fi: recover automatically after a driver or link error: [plan](docs/vorarbeit/2026-11-24-pcie-restpunkte.md)
- [ ] Wi-Fi: enable random MAC addresses. The driver has supported them since kernel r259, the setting in the device package is missing: [groundwork, section 7](docs/vorarbeit/2026-11-24-kleine-posten.md)

**Power, display and temperature**
- [ ] Get rid of unnecessary wakeups while awake (`tuned`, `gvfs-afc`, systemd-oomd): [measurement, last addendum](docs/suspend/2026-11-25-odpm-wach-zerlegung.md)
- [ ] Switch to 60 Hz in power-saving mode and for video: [90 Hz plan](docs/phase5/2026-12-14-5e1-90hz-portierungsplan.md)
- [ ] Highest display brightness for sunlight: implemented, still to be tested outdoors: [groundwork, section 5](docs/vorarbeit/2026-11-24-kleine-posten.md)
- [ ] Emergency brake when overheating (stop cores above 108 °C). The threshold has never been reached so far: [groundwork, section 4](docs/vorarbeit/2026-11-24-kleine-posten.md)

**User interface**
- [ ] More gestures as in Android. The back gesture is done: [back gesture](docs/bedienung/2026-12-14-zurueck-geste.md)

### To be checked on the device

These things are built but have seen little or no daily use. Only the most important ones are listed here. The full list with instructions and expected results is in [open tests](docs/offene-tests.md).

- [ ] Volume and sound of the speakers with Android's tuning (since 2026-12-17)
- [ ] Recording audio and video with sound from within apps
- [ ] Bluetooth with headphones, keyboard and BLE devices
- [ ] Wi-Fi with WPA3 and 802.1X, switching it off and on in Phosh
- [ ] GPS under open sky
- [ ] Notifications while the display is off
- [ ] Photos in Snapshot: dark, backlit, outdoors, all three cameras
- [ ] Battery over a full charge and discharge cycle
- [ ] GPU performance (glmark2) at 848 MHz

### Maintenance

- [ ] Update our own package forks for new Alpine versions: `libcamera`, `gst-plugins-base`, `gnome-settings-daemon`, `phosh`

### Postponed or dropped

| Topic | Reason |
|---|---|
| Fingerprint sensor | Not feasible, the sensor belongs to the isolated Trusty environment ([report](docs/e/2026-10-18-e-spike.md)) |
| NFC | Little use on Linux, driver situation unclear ([report](docs/e/2026-10-18-e-spike.md)) |
| Always-on display | A lot of work, and Phosh has no suitable screen for it ([groundwork, section 5](docs/vorarbeit/2026-11-24-kleine-posten.md)) |
| Image processor of the Tensor chip (ISP) | How to program it is not documented anywhere. The cameras use libcamera and the GPU instead ([investigation](docs/kamera/2026-10-20-isp-spike.md)) |

## Done

The codes in the first column are the names of the phases used throughout the documentation. "Done" is the date since when a part has been usable, or when it was last brought up to Android's level.

| Phase | Result | Done | Documentation |
|---|---|---|---|
| 1 | Boots from internal storage, SSH over USB | 2026-10-12 | [spec](docs/superpowers/specs/2026-10-12-pixel6-pmos-phase1-design.md), [plan](docs/superpowers/plans/2026-10-12-pixel6-pmos-phase1.md) |
| 2 | Phosh user interface, touch, German keyboard | 2026-10-12 | [spec](docs/superpowers/specs/2026-10-12-pixel6-phase2-phosh-touch-design.md), [plan](docs/superpowers/plans/2026-10-12-pixel6-phase2-phosh-touch.md) |
| 3 | Charging, battery level, clean power-off | 2026-10-12 | [spec](docs/superpowers/specs/2026-10-12-pixel6-phase3-akku-laden-design.md), [plan](docs/superpowers/plans/2026-10-12-pixel6-phase3-akku-laden.md) |
| 3 | Battery model as in Android: correct level, ageing and charge cycles | 2026-12-14 | [plan and result](docs/e/2026-12-14-akkumodell-portierungsplan.md) |
| 4 | GPU acceleration (Mali-G78), up to 848 MHz since November | 2026-10-13 | [spec](docs/superpowers/specs/2026-10-12-pixel6-phase4-gpu-design.md) |
| 5a | Own display driver with brightness control, the panel really turns off | 2026-10-13 | [spec](docs/superpowers/specs/2026-10-13-pixel6-phase5a-display-treiber-design.md), [ledger](docs/phase5/2026-10-13-phase5a-ledger.md) |
| 5b, 5c | Display interface and display controller started and stopped by our own code | 2026-10-13 | [ledger 5b](docs/phase5/2026-10-13-phase5b-ledger.md), [ledger 5c](docs/phase5/2026-10-13-phase5c-ledger.md) |
| 5d | Unused parts of the chip powered down, and the display when off | 2026-10-14 | [spec](docs/superpowers/specs/2026-10-13-pixel6-phase5d-energiedomaenen-design.md), [ledger](docs/phase5/2026-10-13-phase5d-ledger.md) |
| 5d | Display also sleeps while the picture does not change (hibernation) | 2026-12-13 | [plan](docs/phase5/2026-11-25-decon-hibernation-plan.md) |
| 5e.1 | 90 Hz, lowered when idle | 2026-12-14 | [plan and result](docs/phase5/2026-12-14-5e1-90hz-portierungsplan.md) |
| 5e.3 | Address translation (SysMMU) for the display | 2026-12-14 | [plan and result](docs/phase5/2026-12-13-5e3-sysmmu-portierungsplan.md) |
| C.1, C.2 | Wi-Fi with Google's driver, connects by itself at boot | 2026-10-14 | [ledger PCIe](docs/wlan/2026-10-14-c1-ledger.md), [ledger Wi-Fi](docs/wlan/2026-10-14-c2-ledger.md) |
| C.2 | The link to the Wi-Fi chip rests when idle, as in Android | 2026-11-24 | [plan and result](docs/wlan/2026-11-24-pcie-l1ss-portierungsplan.md) |
| C.3 | Bluetooth, pairing tested | 2026-10-14 | [ledger](docs/bt/2026-10-14-c3-ledger.md) |
| G | GPS with assistance data from the network (SUPL), starts on demand | 2026-10-16 | [spec](docs/superpowers/specs/2026-10-15-pixel6-g3-gps-dauerbetrieb-design.md), [SUPL](docs/gps/2026-10-16-supl-spike.md) |
| S.1 | Suspend and resume, Wi-Fi stays connected and wakes the phone | 2026-10-17 | [ledger S.1](docs/suspend/2026-10-16-s1-ledger.md), [ledger Wi-Fi during sleep](docs/suspend/2026-10-17-s1b-ledger.md) |
| S.2 | Deep sleep by default, 11.9 mA in daily use (Android: 11 to 12 mA by calculation, without modem) | 2026-12-02 | [comparison with Android](docs/suspend/2026-11-25-android-bezugswert-schlafstrom.md), [history](docs/suspend/2026-11-11-s2-3-naechste-schritte.md) |
| S.2 | USB part of the chip powered down without a cable | 2026-11-23 | [plan and result](docs/suspend/2026-11-21-hsi0-portierungsplan.md) |
| S.2 | Awake with the display off under Phosh: 54 to 58 mA instead of 109 to 119 mA | 2026-12-02 | [breakdown by consumer](docs/suspend/2026-11-25-odpm-wach-zerlegung.md) |
| E.1 | Vibration for notifications (feedbackd) | 2026-10-19 | [report](docs/e/2026-10-18-e-spike.md), [history](docs/status.md#haptik-und-audio-e1-e2) |
| E.2 | Speakers with factory calibration as in Android | 2026-12-15 | [AoC plan](docs/e/2026-10-19-e2-aoc-treiber-plan.md), [calibration](docs/e/2026-12-15-mikrofon-plan.md) |
| E.2 | Speakers: Android's sound tuning (Waves) and the missing right channel, 5 to 7 dB louder | 2026-12-17 | [Causes, measurements, implementation](docs/e/2026-12-17-lautsprecher-waves.md) |
| E.2b | Microphone using all three microphones as in Android | 2026-12-15 | [plan and result](docs/e/2026-12-15-mikrofon-plan.md) |
| E.5 | Flashlight, brightness as in Android | 2026-11-13 | [report](docs/e/2026-11-13-taschenlampe-rea.md) |
| E.4 | All 37 sensors are loaded at boot, screen rotation | 2026-12-16 | [protocol, service and measurements](docs/e/2026-12-15-sensoren-usf-protokoll.md) |
| E.4 | Automatic brightness with Android's curve | 2026-12-16 | [values, implementation and differences](docs/e/2026-12-16-automatische-helligkeit.md) |
| T | Thermal control as in Android | 2026-11-13 | [report](docs/e/2026-11-13-thermal-rea.md) |
| – | Memory clock on demand | 2026-11-12 | [status](docs/mif/2026-11-11-mif-regler-stand.md) |
| K.1 to K.4 | Front camera in the Snapshot camera app | 2026-10-20 | [ledger K.2](docs/kamera/2026-10-20-k2-ledger.md), [ledger K.4](docs/kamera/2026-10-20-k4-ledger.md) |
| K.5 | Image quality: Android's colours, exposure and tone values, noise reduction | 2026-10-25 | [ledger](docs/kamera/2026-10-24-k5a-ledger.md), [noise reduction](docs/kamera/k5d/2026-10-25-k5d-ledger.md) |
| K.6 | Ultra-wide and main camera, autofocus in about 0.4 s | 2026-10-25 | [ledger](docs/kamera/k6/2026-10-25-k6-ledger.md) |
| B | Plasma Mobile next to Phosh, back gesture as in Android | 2026-12-14 | [back gesture](docs/bedienung/2026-12-14-zurueck-geste.md) |
| M.0–M.2 | Modem data backed up, modem powered on, firmware loaded, first reply to AT commands | 2026-12-16 | [description and start guide](docs/telefonie/2026-12-16-modem-start.md) |
| M.3 | Registered on an LTE network with an eSIM, mobile data, SMS over 2G (all by hand) | 2026-12-16 | [description](docs/telefonie/2026-12-16-modem-start.md#m3--netzanmeldung), [SIT protocol](docs/telefonie/2026-12-16-sit-protokoll.md) |
| M.4 | Modem starts with the phone, shown in the user interface, SMS in Chatty, switching between Wi-Fi and mobile data | 2026-12-16 | [description](docs/telefonie/2026-12-16-modem-dienst.md) |

## Documentation

Most of the documents below were written in German.

| File | Content |
|---|---|
| [docs/building.md](docs/building.md) | How to build it, missing files, licences |
| [docs/status.md](docs/status.md) | History with findings, causes and kernel versions |
| [docs/offene-tests.md](docs/offene-tests.md) | Checklist of tests on the device |
| [logbuch.md](logbuch.md) | Log of every attempt on the device |
| [CLAUDE.md](CLAUDE.md) | Current state of the device, facts, pitfalls, emergency switches and working rules |
| [docs/superpowers/](docs/superpowers/) | Specs and plans of the individual phases |
| [docs/vorarbeit/](docs/vorarbeit/) | Analyses of topics that are still open |
| [patches/pmaports/](patches/pmaports/) | All changes to postmarketOS as patches |
| [.claude/skills/](.claude/skills/) | Guides for flashing, SSH, the user interface and going back to Android |

This page is the roadmap. When something is finished, it moves from "To do" to the table under "Done", with a date and a link.
