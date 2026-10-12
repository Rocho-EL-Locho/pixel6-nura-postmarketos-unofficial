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

## 2026-10-12 11:48–12:06 – Task 3: Debug-Shell-Variante gebaut
- **Befehl:** pmaports-Commit `3ecafa9992` („local: device-google-oriole: pmos.debug-shell für ersten Boot“, pkgrel 0→1); `pmbootstrap build device-google-oriole`
- **Ergebnis (Problem 1):** Abbruch `adb -P 5038 kill-server` (exit 127). Ursache: **Virenscanner** (Web-Zugriffsschutz, Dienst `wapd`, nftables-Tabelle `eset_eea_wap`) leitet JEDE ausgehende TCP-Verbindung – auch an localhost – auf `127.0.0.1:33525` um. pmbootstrap hält dadurch Port 5038 (adb) und 4226 (sccache) für belegt. Lösung (Nutzerentscheidung): `scripts/virenscanner-workaround.sh` legt im native-Chroot Wrapper für `adb kill-server` / `sccache --stop-server` an. Strikte Builds zappen den native-Chroot samt Wrapper → **immer `pmbootstrap build --lax`** und Skript nach jedem Zap erneut ausführen.
- **Ergebnis (Problem 2):** `pmbootstrap install` bricht ab: `sed -i $a\XKB_DEFAULT_LAYOUT=de /etc/profile.d/10locale-pmos.sh` – Datei existiert bei console-UI/systemd nicht (pmbootstrap-3.12.0-Fehler bei Locale mit Nicht-US-Layout). Lösung: `pmbootstrap config locale en_US.UTF-8`. Deutsch später auf dem Gerät per `localectl`.
- **Ergebnis:** `pmbootstrap install` (Nutzer, eigenes Terminal) → DONE. Hinweis im Log: „Firewall is enabled, but may not work (couldn't determine if kernel supports nftables)“.
- **Export:** `/tmp/postmarketOS-export/`: `boot.img` 13,8 MB (Header v4, nur Kernel, cmdline leer), `vendor_boot.img` 12,8 MB (Header v4, Ramdisk + DTB 61761 B), `google-oriole.img` 1,38 GB.
- **vendor_cmdline:** `quiet splash plymouth.ignore-serial-consoles plymouth.prefer-fbcon clk_ignore_unused regulator_ignore_unused pmos.debug-shell pmos_boot_uuid=b4fecd8c-… pmos_root_uuid=bb748202-… pmos_rootfsopts=defaults`
- **Pakete im Rootfs:** `linux-postmarketos-gs101-7.0.6-r0`, `device-google-oriole-6-r1`, `soc-google-gs101-1-r0`
- **Boot-Stufe:** –
- **Nächster Schritt:** Task 4 (Gerät vorbereiten: Update, Factory-Image, Entsperren)
