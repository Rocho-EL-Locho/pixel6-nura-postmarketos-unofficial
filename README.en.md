# Pixel 6 with postmarketOS

Personal port of postmarketOS to the Google Pixel 6 (`google-oriole`, Tensor gs101). The goal is a phone for daily use that behaves like
it does under Android. The documentation, commit messages and most code comments are in German; [README.md](README.md) has the full roadmap.

**Most of the code and text was written with the help of AI (Claude). Please do not submit any of it to postmarketOS**, whose policy
forbids AI-generated contributions. This is not an official project of Google or postmarketOS. Use it at your own risk: some of the
scripts write to boot partitions or poke hardware registers.

## State (December 2026)

| Area | State |
|---|---|
| Display, touch, GPU | own DRM driver, 90 Hz, hibernation, Mali-G78 with panfrost |
| Wi-Fi, Bluetooth, GPS | work (Google's bcmdhd; GPS daemons from Android run in a chroot) |
| Suspend | suspend-to-RAM, about 12 mA, close to Android |
| Charging, battery, thermal | same limits and battery model as Android |
| Cameras | all three, with autofocus, through libcamera |
| Sound | speakers, microphones, vibration |
| Sensors | rotation, automatic brightness; proximity is not connected yet |
| Modem | LTE data, SMS, first VoLTE call works; incoming calls are untested |
| **Emergency calls** | **never tested, do not rely on this phone for them** |
| Fingerprint, NFC | not supported |

How to build it, which files are missing and why, and the licences: [docs/nachbauen.md](docs/nachbauen.md) (German).
