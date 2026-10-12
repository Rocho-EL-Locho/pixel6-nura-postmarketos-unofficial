# Logbuch – Pixel 6 postmarketOS

Format je Eintrag:

## JJJJ-MM-TT HH:MM – <Kurztitel>
- **Befehl:** `<exakter Befehl>`
- **Ergebnis:** <was passiert ist, Fehlermeldungen wörtlich>
- **Boot-Stufe:** <– | 1 Kernel | 2 Initramfs | 3 Netzwerk | 4 Rootfs/SSH>
- **Nächster Schritt:** <…>

---

## 2026-10-12 – Projektstart
- **Befehl:** `sudo pacman -S --needed pmbootstrap android-tools android-udev inetutils`; `sudo usermod -aG adbusers user`
- **Ergebnis:** pmbootstrap 3.12.0, adb 1.0.41, fastboot 37.0.0-android-tools, udev-Regel `51-android.rules`, `telnet` und `unpack_bootimg` vorhanden. Gruppe `adbusers` (GID 947) neu angelegt, Nutzer eingetragen (wirkt nach Neuanmeldung).
- **Boot-Stufe:** –
- **Nächster Schritt:** Task 2 (pmaports klonen, pmbootstrap init)
