# What is done

Everything that is finished, by topic, newest first. For what works today see the [README](../README.md); the detailed history with findings and causes is in [status.md](status.md) (German).

The codes in the first column are the names of the phases in the documentation. “Done” means since when the part has been usable, or when it was last brought up to Android's level. Older rows describe the state on their date.

## System and updates

| Phase | Result | Done | Documentation |
|---|---|---|---|
| – | The shell no longer crashes when the hotspot is switched off (`plasma-nm` r100), and the helper service for smooth sound (`rtkit`) no longer dies after many suspends (`oriole-system` 1.12.0) | 2026-12-25 | [history](status.md) |
| – | Kernel on Linux 7.3.11 (r339) and graphics driver mesa 26.3.3. The battery is now also recognized when the PIN is entered minutes after the start | 2026-12-24 | [history](status.md) |
| – | Our changed packages (Mesa, GStreamer, NetworkManager and others) follow Alpine: a daily watcher notices new versions, regenerates the recipe with our change and opens an issue and a pull request for it; building and checking on the phone stay manual | 2026-12-22 | [pmaports-oriole](https://github.com/Rocho-EL-Locho/pmaports-oriole) |
| – | System updates can be undone: `oriole-upgrade --rollback` restores exactly the state before the update (tested on the phone with 119 changes, 27 s) | 2026-12-22 | [Guide](install.md#6-updates) |
| – | Kernel on Linux 7.3.10 (r334). At start and reboot the memory clock now behaves like on Android; before, first boots from a newly written slot sometimes aborted shortly after the PIN (5 of 5 good so far with r334) | 2026-12-22 | [Cause and fix](2026-12-22-r331-kaltstart.md) |
| – | Every component in its own English repository with releases; the kernel and libcamera are built straight from their tags, all build recipes in [pmaports-oriole](https://github.com/Rocho-EL-Locho/pmaports-oriole) | 2026-12-18 | [history](status.md) (German) |
| – | Kernel on the stable 7.3.9 release instead of a pre-release from October | 2026-12-18 | [history](status.md) (German) |
| – | Memory clock on demand | 2026-11-12 | [status](mif/2026-11-11-mif-regler-stand.md) |
| 1 | Boots from internal storage, SSH over USB | 2026-10-12 | [spec](superpowers/specs/2026-10-12-pixel6-pmos-phase1-design.md), [plan](superpowers/plans/2026-10-12-pixel6-pmos-phase1.md) |

## Encryption and fingerprint

| Phase | Result | Done | Documentation |
|---|---|---|---|
| V | Encryption like Android: the whole root encrypted, data through the encryption in the UFS controller (FMP), PIN protection through Weaver in the Titan M2, unlocking at boot with unl0kr, charging display and recovery passphrase ([oriole-fde](https://github.com/Rocho-EL-Locho/oriole-fde)); sleep, kernel updates through the A/B slots and charging mode checked, sleep current as before (14 mA) | 2026-12-20 | [Plan and acceptance](e/2026-12-19-verschluesselung-plan.md) |
| V | The Titan M2 throttles wrong PINs as on Android: 1 minute after the 5th failed attempt, then 5, 15, 30 minutes and ever longer (found in the Titan firmware, checked on the phone); [oriole-fde](https://github.com/Rocho-EL-Locho/oriole-fde) 0.1.3 shows the wait | 2026-12-19 | [Report](e/2026-12-19-titan-weaver-drosselung.md) |
| F | In-display fingerprint sensor: Android's service and Trusty app in an isolated environment, enrolment in the settings, unlocking the screen | 2026-12-17 | [Description](e/2026-12-17-fingerabdruck.md) |

## User interface and gestures

| Phase | Result | Done | Documentation |
|---|---|---|---|
| B | Handling as on Android: swipes on the home screen no longer get lost (`plasma-mobile` r102), pressing the power key twice opens the camera without locking (`powerdevil` r103, `oriole-plasma` 1.4.0), back gesture for KWin 6.8.4-r5, hotspot also while WiFi is off (`plasma-nm` r101) | 2026-12-31 | [swipes](bedienung/2026-12-29-verlorene-wische.md), [gestures](bedienung/2026-12-29-gesten-und-apps.md) |
| B | GNOME app icons (camera, image viewer, audio player …) without a black square in Plasma: fork `qt6-qtsvg` with a patch for Qt's SVG reader | 2026-12-19 | [history](status.md) (German) |
| B | Only one PIN prompt after boot: Plasma no longer locks again right after login ([oriole-plasma](https://github.com/Rocho-EL-Locho/oriole-plasma) 1.1.0) | 2026-12-18 | [history](status.md) (German) |
| B | Plasma Mobile next to Phosh, back gesture as in Android | 2026-12-14 | [back gesture](bedienung/2026-12-14-zurueck-geste.md) |
| 2 | Phosh user interface, touch, German keyboard | 2026-10-12 | [spec](superpowers/specs/2026-10-12-pixel6-phase2-phosh-touch-design.md), [plan](superpowers/plans/2026-10-12-pixel6-phase2-phosh-touch.md) |

## Display and graphics

| Phase | Result | Done | Documentation |
|---|---|---|---|
| 4 | GPU level by Android's table instead of jumping to the highest one, swiping just as smooth (kernel r338) | 2026-12-24 | [history](status.md) |
| 5e.1 | 60 Hz in power-saving mode and for videos up to 30 frames per second | 2026-12-17 | [90 Hz plan](phase5/2026-12-14-5e1-90hz-portierungsplan.md) |
| 5e.1 | 90 Hz, lowered when idle | 2026-12-14 | [plan and result](phase5/2026-12-14-5e1-90hz-portierungsplan.md) |
| 5e.3 | Address translation (SysMMU) for the display | 2026-12-14 | [plan and result](phase5/2026-12-13-5e3-sysmmu-portierungsplan.md) |
| 5d | Display also sleeps while the picture does not change (hibernation) | 2026-12-13 | [plan](phase5/2026-11-25-decon-hibernation-plan.md) |
| 5d | Unused parts of the chip powered down, and the display when off | 2026-10-14 | [spec](superpowers/specs/2026-10-13-pixel6-phase5d-energiedomaenen-design.md), [ledger](phase5/2026-10-13-phase5d-ledger.md) |
| 4 | GPU acceleration (Mali-G78), up to 848 MHz since November | 2026-10-13 | [spec](superpowers/specs/2026-10-12-pixel6-phase4-gpu-design.md) |
| 5a | Own display driver with brightness control, the panel really turns off | 2026-10-13 | [spec](superpowers/specs/2026-10-13-pixel6-phase5a-display-treiber-design.md), [ledger](phase5/2026-10-13-phase5a-ledger.md) |
| 5b, 5c | Display interface and display controller started and stopped by our own code | 2026-10-13 | [ledger 5b](phase5/2026-10-13-phase5b-ledger.md), [ledger 5c](phase5/2026-10-13-phase5c-ledger.md) |

## Wi-Fi, Bluetooth, GPS and NFC

| Phase | Result | Done | Documentation |
|---|---|---|---|
| – | NFC: cards are found reliably, also next to camera and flashlight, and the phone sleeps with a card on it. Four hangs in the NFC part of Linux fixed on the way (kernel r340, `neard` r100, `oriole-system` 1.13.0). Reading and writing NFC stickers is not tried yet | 2026-12-31 | [NFC](nfc/2026-12-29-nfc.md) |
| C.2, M | WiFi hotspot as on Android: next to WiFi or over mobile data, WPA2 and WPA3, tested with a second phone (kernel r338, `networkmanager` r104, `oriole-system` 1.11.0, `oriole-modem` 1.3.0) | 2026-12-24 | [history](status.md) |
| C.3 | Bluetooth link to the chip at 4 Mbaud like on Android (kernel r335), switching it on takes 2.0 instead of 2.4 s | 2026-12-22 | [Measurements](bt/2026-10-14-c3-ledger.md) |
| C.2 | Wi-Fi with WPA3 like Android, also on mixed WPA2/WPA3 networks ([bcmdhd-gs101](https://github.com/Rocho-EL-Locho/bcmdhd-gs101) 1.2) | 2026-12-22 | [Causes and fix](wlan/2026-12-22-wpa3-sae.md) |
| C.2 | Wi-Fi with a random address per network like Android (since kernel r259, verified 2026-12-17) | 2026-12-17 | [Preparation, section 7](vorarbeit/2026-11-24-kleine-posten.md) |
| C.3 | Bluetooth “off” cuts power to the chip, sleep behaviour like Android | 2026-12-17 | [Ledger](bt/2026-10-14-c3-ledger.md) |
| C.3 | Bluetooth line state during sleep as on Android | 2026-12-17 | [Ledger](bt/2026-10-14-c3-ledger.md) |
| C.3 | Bluetooth devices stay connected in deep sleep and can wake the phone | 2026-12-17 | [Description](bt/2026-12-17-telefonieren-bluetooth.md) |
| C.2 | Wi-Fi restarts itself within 13 seconds after a chip crash, like Android | 2026-12-17 | [Description and measurement](wlan/2026-12-17-wlan-heilung.md) |
| C.2 | The link to the Wi-Fi chip rests when idle, as in Android | 2026-11-24 | [plan and result](wlan/2026-11-24-pcie-l1ss-portierungsplan.md) |
| G | GPS with assistance data from the network (SUPL), starts on demand, confirmed by the user 2026-12-17 | 2026-10-16 | [Spec](superpowers/specs/2026-10-15-pixel6-g3-gps-dauerbetrieb-design.md), [SUPL](gps/2026-10-16-supl-spike.md) |
| C.1, C.2 | Wi-Fi with Google's driver, connects by itself at boot | 2026-10-14 | [ledger PCIe](wlan/2026-10-14-c1-ledger.md), [ledger Wi-Fi](wlan/2026-10-14-c2-ledger.md) |
| C.3 | Bluetooth, pairing tested | 2026-10-14 | [ledger](bt/2026-10-14-c3-ledger.md) |

## Telephony and mobile data

| Phase | Result | Done | Documentation |
|---|---|---|---|
| M | Incoming calls wake the phone from deep sleep: it rings about one second after waking up (one real call after 30 s of sleep; text messages over the same connection also wake it after 12 minutes) | 2026-12-22 | [Evaluation](telefonie/2026-12-16-modem-dienst.md) |
| M | Calls: volume keys in 7 steps, louder speakerphone with Android's voice processing, screen off at the ear ([oriole-modem](https://github.com/Rocho-EL-Locho/oriole-modem)). Also fixed: after a fresh install the speaker was about 6.5 dB too quiet ([oriole-audio](https://github.com/Rocho-EL-Locho/oriole-audio) 1.0.1) | 2026-12-22 | [Call volume](telefonie/2026-12-17-gespraechslautstaerke.md) |
| M | Warning messages of the mobile networks (cell broadcast, DE-Alert) with tone, vibration and display by Android's rules; no real warning received yet | 2026-12-22 | [State and tests](telefonie/2026-12-22-warnmeldungen.md) |
| M.4 | Push messages over mobile data wake the sleeping phone | 2026-12-17 | [Causes, measurements, implementation](telefonie/2026-12-17-push-mobilfunk.md) |
| M.0–M.2 | Modem data backed up, modem powered on, firmware loaded, first reply to AT commands | 2026-12-16 | [description and start guide](telefonie/2026-12-16-modem-start.md) |
| M.3 | Registered on an LTE network with an eSIM, mobile data, SMS over 2G (all by hand) | 2026-12-16 | [description](telefonie/2026-12-16-modem-start.md#m3--netzanmeldung), [SIT protocol](telefonie/2026-12-16-sit-protokoll.md) |
| M.4 | Modem starts with the phone, shown in the user interface, SMS in Chatty, switching between Wi-Fi and mobile data | 2026-12-16 | [description](telefonie/2026-12-16-modem-dienst.md) |

## Camera and video

| Phase | Result | Done | Documentation |
|---|---|---|---|
| K.6 | Camera: tapping focuses at that place (libcamera r57, `plasma-camera` r105). Exposure at that place and no bands under flickering lamps are built in, but not tried on the phone yet | 2026-12-31 | [tapping](kamera/k6/2026-12-30-antippen.md), [lamps](kamera/k6/2026-12-30-flimmern.md) |
| K.6 | Camera with less power and faster: the GPU needs 1.0 instead of 2.3 W with the app open, the autofocus is sharp about 0.25 seconds after a pan, videos show the middle of the picture (kernel r338, libcamera r56, `plasma-camera` r104) | 2026-12-24 | [history](status.md) |
| K.6 | Main camera with optical image stabilizer (only about 15 % of the shake is left in the hand) and flash for photos: Plasma Camera has a switch for off, on and auto (kernel r337, libcamera r55) | 2026-12-24 | [implementation](kamera/k6/2026-12-22-ois-blitz-r337.md) |
| – | Video codec of the Tensor chip (MFC) with our own driver: H.264, HEVC, VP8 and VP9 are played and recorded in hardware, in Firefox too (H.264). Decoding a 1080p60 video costs 72 instead of 1028 mW. Video recording in Plasma Camera repaired as well | 2026-12-22 | [Driver, tests, measurements](video/2026-12-22-mfc-treiber.md) |
| K | libcamera on the current release 0.8.0 ([libcamera-gs101](https://github.com/Rocho-EL-Locho/libcamera-gs101) v0.8.0-r54): all three cameras work as before, the tuning files now live in `ipa/softisp/` | 2026-12-19 | [History](status.md) |
| K.4 | Minor bugs in the camera driver fixed (M1 to M6) | 2026-12-17 | [Ledger K.4](kamera/2026-10-20-k4-ledger.md) |
| K.5 | Image quality: Android's colours, exposure and tone values, noise reduction | 2026-10-25 | [ledger](kamera/2026-10-24-k5a-ledger.md), [noise reduction](kamera/k5d/2026-10-25-k5d-ledger.md) |
| K.6 | Ultra-wide and main camera, autofocus in about 0.4 s | 2026-10-25 | [ledger](kamera/k6/2026-10-25-k6-ledger.md) |
| K.1 to K.4 | Front camera in the Snapshot camera app | 2026-10-20 | [ledger K.2](kamera/2026-10-20-k2-ledger.md), [ledger K.4](kamera/2026-10-20-k4-ledger.md) |

## Sound, vibration and sensors

| Phase | Result | Done | Documentation |
|---|---|---|---|
| E.2 | Speakers: Android's sound tuning (Waves) and the missing right channel, 5 to 7 dB louder | 2026-12-17 | [Causes, measurements, implementation](e/2026-12-17-lautsprecher-waves.md) |
| E.2 | Speakers: channels follow the screen rotation, current limits like Android | 2026-12-17 | [Addendum](e/2026-12-17-lautsprecher-waves.md) |
| E.1 | Vibration with adjustable strength and factory calibration | 2026-12-17 | [Groundwork, section 1](vorarbeit/2026-11-24-kleine-posten.md) |
| E.2 | Device file `/dev/aoc` restricted to root, AoC audio buffer protected | 2026-12-17 | [Preparation](vorarbeit/2026-11-24-kleine-posten.md) |
| E.4 | Proximity sensor: screen off at the ear during calls like Android | 2026-12-17 | [Sequence and implementation](e/2026-12-15-sensoren-usf-protokoll.md#9-näherung-bildschirm-am-ohr-aus-2026-12-17-gerät-r59) |
| E.4 | All 37 sensors are loaded at boot, screen rotation | 2026-12-16 | [protocol, service and measurements](e/2026-12-15-sensoren-usf-protokoll.md) |
| E.4 | Automatic brightness with Android's curve | 2026-12-16 | [values, implementation and differences](e/2026-12-16-automatische-helligkeit.md) |
| E.2 | Speakers with factory calibration as in Android | 2026-12-15 | [AoC plan](e/2026-10-19-e2-aoc-treiber-plan.md), [calibration](e/2026-12-15-mikrofon-plan.md) |
| E.2b | Microphone using all three microphones as in Android | 2026-12-15 | [plan and result](e/2026-12-15-mikrofon-plan.md) |
| E.5 | Flashlight, brightness as in Android | 2026-11-13 | [report](e/2026-11-13-taschenlampe-rea.md) |
| E.1 | Vibration for notifications (feedbackd) | 2026-10-19 | [report](e/2026-10-18-e-spike.md), [history](status.md#haptik-und-audio-e1-e2) |

## Battery, charging and sleep

| Phase | Result | Done | Documentation |
|---|---|---|---|
| – | Switch "Limit charging to 80%" in the energy settings of Plasma Mobile (`powerdevil` r101) | 2026-12-24 | [history](status.md) |
| – | Protection for battery and case: charge limit that also stays after a restart; from 40 degrees at the case the phone charges slower, from 43 degrees CPU and GPU slow down as well (kernel r337, `oriole-system` 1.10.0) | 2026-12-24 | [history](status.md) |
| S.1 | With Wi-Fi kept on in sleep the phone sleeps through on the home network too: the display stays off after background wakeups, Wi-Fi stays connected across sleep, KDE Connect no longer wakes it (36 instead of 174 mA) | 2026-12-20 | [Causes and fix](suspend/2026-12-20-wlan-weckt-im-heimnetz.md) |
| 3 | Powered off while plugged in: charging screen like Android instead of a restart | 2026-12-17 | [Cause and implementation](e/2026-12-17-lademodus.md) |
| S.2 | Unnecessary wakeups while awake removed | 2026-12-17 | [Addendum](suspend/2026-11-25-odpm-wach-zerlegung.md) |
| 3 | Battery model as in Android: correct level, ageing and charge cycles | 2026-12-14 | [plan and result](e/2026-12-14-akkumodell-portierungsplan.md) |
| S.2 | Deep sleep by default, 11.9 mA in daily use (Android: 11 to 12 mA by calculation, without modem) | 2026-12-02 | [comparison with Android](suspend/2026-11-25-android-bezugswert-schlafstrom.md), [history](suspend/2026-11-11-s2-3-naechste-schritte.md) |
| S.2 | Awake with the display off under Phosh: 54 to 58 mA instead of 109 to 119 mA | 2026-12-02 | [breakdown by consumer](suspend/2026-11-25-odpm-wach-zerlegung.md) |
| S.2 | USB part of the chip powered down without a cable | 2026-11-23 | [plan and result](suspend/2026-11-21-hsi0-portierungsplan.md) |
| T | Thermal control as in Android | 2026-11-13 | [report](e/2026-11-13-thermal-rea.md) |
| S.1 | Suspend and resume, Wi-Fi stays connected and wakes the phone | 2026-10-17 | [ledger S.1](suspend/2026-10-16-s1-ledger.md), [ledger Wi-Fi during sleep](suspend/2026-10-17-s1b-ledger.md) |
| 3 | Charging, battery level, clean power-off | 2026-10-12 | [spec](superpowers/specs/2026-10-12-pixel6-phase3-akku-laden-design.md), [plan](superpowers/plans/2026-10-12-pixel6-phase3-akku-laden.md) |
