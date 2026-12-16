# Pixel 6 with postmarketOS (Nura)

Port of [Nura](https://nura.eco) (formerly postmarketOS) to the Google Pixel 6 (`google-oriole`, Tensor gs101). The goal is a phone for daily use that behaves like
it does under Android. The documentation, commit messages and most code comments are in German; [README.md](README.md) has the full roadmap.

> [!IMPORTANT]
> **Please report bugs and ask questions only here: [issues of this repository](../../issues). Never at Nura or postmarketOS.**
>
> Most of the code and text was written with AI (Claude). Nura [forbids AI-generated contributions](https://docs.nura.eco/policies-and-processes/development/ai-policy.html). Please respect that: do not submit anything from here to them, not even in part or rewritten, and do not ask for help with this project in their issue tracker or chat.
>
> This is not an official project of Nura, postmarketOS or Google.

> [!WARNING]
> **Emergency calls have never been tested. Do not rely on this phone for them.** Use everything at your own risk: installing erases all data, and some of the tools access the hardware directly.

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
