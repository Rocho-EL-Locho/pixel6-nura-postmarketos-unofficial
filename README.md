# Pixel 6 with postmarketOS (Nura)

Linux instead of Android on the Google Pixel 6 (`google-oriole`, Tensor gs101), based on [Nura](https://nura.eco), formerly known as postmarketOS. The goal is a phone for daily use that behaves the way it does under Android.

**It works:** The Pixel 6 boots into Linux on its own, has a touch interface, Wi-Fi and mobile data, takes photos, plays sound, sends text messages and made its first phone call on 16 December 2026. Asleep, it uses about as little power as under Android. The project started on 12 October 2026 and has reached kernel package r322. It is still too early to use it as your only phone, mainly because of telephony.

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

As of 17 December 2026, kernel r322, device package r69. ✅ works · 🟡 works partly or is barely tested · ❌ does not work

| | Area | What works today |
|---|---|---|
| ✅ | Booting | boots from internal storage, on the mobile network after about 48 seconds |
| ✅ | User interface | Phosh or Plasma Mobile, touch, on-screen keyboard; Android's back gesture under Plasma Mobile |
| ✅ | Display | 90 Hz, saves power when idle, screen rotation; automatic brightness under Plasma Mobile |
| ✅ | Graphics | full GPU acceleration, up to 848 MHz |
| ✅ | Wi-Fi | connects on its own, even after the Wi-Fi chip crashes, stays connected while asleep, messages wake the phone |
| ✅ | Mobile data and SMS | LTE with eSIM, IPv4 and IPv6, switches between Wi-Fi and mobile data by itself, messages wake the phone even without Wi-Fi |
| ✅ | Battery | deep sleep at about 12 mA as in Android (measured without the modem), correct battery level |
| ✅ | Cameras | main, ultra-wide and front camera; the main camera focuses in about 0.4 seconds |
| ✅ | Sound | stereo speakers with Android's sound tuning and factory calibration, all three microphones |
| ✅ | Vibration, flashlight, thermal control | as in Android |
| 🟡 | Calls | making and receiving calls over VoLTE works, earpiece and microphone too. Volume keys and louder speakerphone are built in but not yet tested during a call |
| ✅ | GPS | finds your location, in under a minute at a window, with assistance data from the network |
| 🟡 | Bluetooth | pairing, music and call audio work (tested with a laptop), real headsets and keyboards not tested yet |
| 🟡 | Charging | works, shows a charging screen while powered off like Android; fast charging and different chargers not yet tested |
| ✅ | Proximity sensor | the screen turns off at the ear during calls and back on afterwards |
| 🟡 | Headphones and devices on the USB-C port | the phone supplies 5 V to attached devices and can act as USB host, not yet tested with real devices |
| ✅ | Fingerprint | enrol a finger in the settings and unlock the screen with it; matching runs in the isolated part of the processor, as on Android |
| ❌ | NFC | not planned |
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

### Up next

- [ ] **Fingerprint in daily use:** Unlocking has worked since 2026-12-17. Still open: hit rate, behaviour after a night, and power consumption: [status](docs/e/2026-12-17-fingerabdruck.md).

### Still missing for daily use

- [ ] **Volume during calls:** Volume keys, louder speakerphone and Android's voice processing have been built in since 2026-12-17, the test with a real call is still pending: [description](docs/telefonie/2026-12-17-gespraechslautstaerke.md).
- [ ] **Calls:** Network, mobile data and SMS have worked on their own since 2026-12-16, and calls over VoLTE work in both directions (incoming calls confirmed by the user on 2026-12-17). Untested: emergency calls and waking from sleep by a call: [status and open points](docs/telefonie/2026-12-16-modem-dienst.md). Another project has already made calls with this modem: [comparison](docs/telefonie/2026-12-16-vergleich-pixel6-mainline-nura.md).
- [ ] **Battery life with the radio on:** measure overnight consumption. Push messages during sleep without Wi-Fi have worked since 2026-12-17: [description](docs/telefonie/2026-12-17-push-mobilfunk.md).
- [ ] **Charging on any charger:** Added on 2026-12-16: USB-A cables, fast charging at 9 V, limits by battery temperature and a full 100 % instead of 85 %. Checked on a laptop, the test with chargers is still open: [description and results](docs/e/2026-12-16-laden-wie-android.md), [test list](docs/offene-tests.md). Wireless charging has not been looked at.
- [ ] **Headphones and USB devices on the USB-C port:** built in since 2026-12-17, still to be tested with headphones or a USB stick: [description](docs/e/2026-12-17-usb-c-geraete.md).

### Finishing what is there

**Ton**
- [ ] Microphone: clarify Android's tuning 62: [plan](docs/e/2026-12-15-mikrofon-plan.md)

**Camera**
- [ ] Autofocus of the main camera with Android's thresholds, optical image stabilisation, noise measurement in daylight: [ledger K.6](docs/kamera/k6/2026-10-25-k6-ledger.md)
- [ ] Remaining exposure work (Delta-Y, smoothing) and comparison with a newer Pixel: [ledger K.5](docs/kamera/2026-10-24-k5a-ledger.md)
- [ ] Flash for photos: [groundwork, section 3](docs/vorarbeit/2026-11-24-kleine-posten.md)

**Wireless**
- [ ] MMS: the data connection can be set up, but the server accepts no connections: [status](docs/telefonie/2026-12-16-modem-dienst.md#offen)
- [ ] Phone calls over a Bluetooth headset and in the car. Built in on 2026-12-17 and tested with a laptop acting as the headset, a real call is still to be done: [description](docs/bt/2026-12-17-telefonieren-bluetooth.md)
- [ ] Bluetooth: 4 Mbaud: [plan](docs/vorarbeit/2026-11-24-bluetooth-stromsparen.md)

**Power, display and temperature**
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
- [ ] Notifications while the display is off
- [ ] Photos in Snapshot: dark, backlit, outdoors, all three cameras
- [ ] Battery over a full charge and discharge cycle
- [ ] GPU performance (glmark2) at 848 MHz

### Maintenance

- [ ] Update our own package forks for new Alpine versions: `libcamera`, `gst-plugins-base`, `gnome-settings-daemon`, `phosh`

### Postponed or dropped

| Topic | Reason |
|---|---|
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
| 3 | Powered off while plugged in: charging screen like Android instead of a restart | 2026-12-17 | [Cause and implementation](docs/e/2026-12-17-lademodus.md) |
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
| C.2 | Wi-Fi with a random address per network like Android (since kernel r259, verified 2026-12-17) | 2026-12-17 | [Preparation, section 7](docs/vorarbeit/2026-11-24-kleine-posten.md) |
| C.3 | Bluetooth “off” cuts power to the chip, sleep behaviour like Android | 2026-12-17 | [Ledger](docs/bt/2026-10-14-c3-ledger.md) |
| G | GPS with assistance data from the network (SUPL), starts on demand, confirmed by the user 2026-12-17 | 2026-10-16 | [Spec](docs/superpowers/specs/2026-10-15-pixel6-g3-gps-dauerbetrieb-design.md), [SUPL](docs/gps/2026-10-16-supl-spike.md) |
| S.1 | Suspend and resume, Wi-Fi stays connected and wakes the phone | 2026-10-17 | [ledger S.1](docs/suspend/2026-10-16-s1-ledger.md), [ledger Wi-Fi during sleep](docs/suspend/2026-10-17-s1b-ledger.md) |
| S.2 | Deep sleep by default, 11.9 mA in daily use (Android: 11 to 12 mA by calculation, without modem) | 2026-12-02 | [comparison with Android](docs/suspend/2026-11-25-android-bezugswert-schlafstrom.md), [history](docs/suspend/2026-11-11-s2-3-naechste-schritte.md) |
| S.2 | USB part of the chip powered down without a cable | 2026-11-23 | [plan and result](docs/suspend/2026-11-21-hsi0-portierungsplan.md) |
| S.2 | Awake with the display off under Phosh: 54 to 58 mA instead of 109 to 119 mA | 2026-12-02 | [breakdown by consumer](docs/suspend/2026-11-25-odpm-wach-zerlegung.md) |
| E.1 | Vibration for notifications (feedbackd) | 2026-10-19 | [report](docs/e/2026-10-18-e-spike.md), [history](docs/status.md#haptik-und-audio-e1-e2) |
| E.2 | Speakers with factory calibration as in Android | 2026-12-15 | [AoC plan](docs/e/2026-10-19-e2-aoc-treiber-plan.md), [calibration](docs/e/2026-12-15-mikrofon-plan.md) |
| E.2 | Speakers: Android's sound tuning (Waves) and the missing right channel, 5 to 7 dB louder | 2026-12-17 | [Causes, measurements, implementation](docs/e/2026-12-17-lautsprecher-waves.md) |
| E.2 | Speakers: channels follow the screen rotation, current limits like Android | 2026-12-17 | [Addendum](docs/e/2026-12-17-lautsprecher-waves.md) |
| E.1 | Vibration with adjustable strength and factory calibration | 2026-12-17 | [Groundwork, section 1](docs/vorarbeit/2026-11-24-kleine-posten.md) |
| K.4 | Minor bugs in the camera driver fixed (M1 to M6) | 2026-12-17 | [Ledger K.4](docs/kamera/2026-10-20-k4-ledger.md) |
| 5e.1 | 60 Hz in power-saving mode and for videos up to 30 frames per second | 2026-12-17 | [90 Hz plan](docs/phase5/2026-12-14-5e1-90hz-portierungsplan.md) |
| S.2 | Unnecessary wakeups while awake removed | 2026-12-17 | [Addendum](docs/suspend/2026-11-25-odpm-wach-zerlegung.md) |
| C.3 | Bluetooth line state during sleep as on Android | 2026-12-17 | [Ledger](docs/bt/2026-10-14-c3-ledger.md) |
| C.3 | Bluetooth devices stay connected in deep sleep and can wake the phone | 2026-12-17 | [Description](docs/bt/2026-12-17-telefonieren-bluetooth.md) |
| C.2 | Wi-Fi restarts itself within 13 seconds after a chip crash, like Android | 2026-12-17 | [Description and measurement](docs/wlan/2026-12-17-wlan-heilung.md) |
| E.2b | Microphone using all three microphones as in Android | 2026-12-15 | [plan and result](docs/e/2026-12-15-mikrofon-plan.md) |
| E.5 | Flashlight, brightness as in Android | 2026-11-13 | [report](docs/e/2026-11-13-taschenlampe-rea.md) |
| E.4 | All 37 sensors are loaded at boot, screen rotation | 2026-12-16 | [protocol, service and measurements](docs/e/2026-12-15-sensoren-usf-protokoll.md) |
| E.4 | Automatic brightness with Android's curve | 2026-12-16 | [values, implementation and differences](docs/e/2026-12-16-automatische-helligkeit.md) |
| E.2 | Device file `/dev/aoc` restricted to root, AoC audio buffer protected | 2026-12-17 | [Preparation](docs/vorarbeit/2026-11-24-kleine-posten.md) |
| E.4 | Proximity sensor: screen off at the ear during calls like Android | 2026-12-17 | [Sequence and implementation](docs/e/2026-12-15-sensoren-usf-protokoll.md#9-näherung-bildschirm-am-ohr-aus-2026-12-17-gerät-r59) |
| T | Thermal control as in Android | 2026-11-13 | [report](docs/e/2026-11-13-thermal-rea.md) |
| – | Memory clock on demand | 2026-11-12 | [status](docs/mif/2026-11-11-mif-regler-stand.md) |
| K.1 to K.4 | Front camera in the Snapshot camera app | 2026-10-20 | [ledger K.2](docs/kamera/2026-10-20-k2-ledger.md), [ledger K.4](docs/kamera/2026-10-20-k4-ledger.md) |
| K.5 | Image quality: Android's colours, exposure and tone values, noise reduction | 2026-10-25 | [ledger](docs/kamera/2026-10-24-k5a-ledger.md), [noise reduction](docs/kamera/k5d/2026-10-25-k5d-ledger.md) |
| K.6 | Ultra-wide and main camera, autofocus in about 0.4 s | 2026-10-25 | [ledger](docs/kamera/k6/2026-10-25-k6-ledger.md) |
| B | Plasma Mobile next to Phosh, back gesture as in Android | 2026-12-14 | [back gesture](docs/bedienung/2026-12-14-zurueck-geste.md) |
| M.0–M.2 | Modem data backed up, modem powered on, firmware loaded, first reply to AT commands | 2026-12-16 | [description and start guide](docs/telefonie/2026-12-16-modem-start.md) |
| M.3 | Registered on an LTE network with an eSIM, mobile data, SMS over 2G (all by hand) | 2026-12-16 | [description](docs/telefonie/2026-12-16-modem-start.md#m3--netzanmeldung), [SIT protocol](docs/telefonie/2026-12-16-sit-protokoll.md) |
| M.4 | Modem starts with the phone, shown in the user interface, SMS in Chatty, switching between Wi-Fi and mobile data | 2026-12-16 | [description](docs/telefonie/2026-12-16-modem-dienst.md) |
| M.4 | Push messages over mobile data wake the sleeping phone | 2026-12-17 | [Causes, measurements, implementation](docs/telefonie/2026-12-17-push-mobilfunk.md) |
| F | In-display fingerprint sensor: Android's service and Trusty app in an isolated environment, enrolment in the settings, unlocking the screen | 2026-12-17 | [Description](docs/e/2026-12-17-fingerabdruck.md) |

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
