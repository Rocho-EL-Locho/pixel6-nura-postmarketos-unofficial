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

## 2026-10-12 11:47 – pmaports geklont, pmbootstrap init
- **Befehl:** `git clone …/pmaports.git pmaports && git switch -c local/oriole origin/main` (Basis `ec98dddc8d`); `~/.config/pmbootstrap_v3.cfg` vorbelegt, dann `yes "" | pmbootstrap init`; `pmbootstrap config ssh_keys True`
- **Ergebnis:** device google-oriole (testing), aports `~/Projekte/Pixel6/pmaports`, UI console, Service-Manager default → **systemd** (Kanal `systemd-edge`), user `user`, hostname `pixel6`, de_DE.UTF-8, Europe/Berlin, SSH-Pubkeys (4 Stück aus `~/.ssh/*.pub`) werden aufs Gerät kopiert, „Build outdated packages“ = y.
- **Boot-Stufe:** –
- **Nächster Schritt:** Task 3 (Debug-Shell-Variante bauen)
