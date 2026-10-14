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

## 2026-10-12 12:40–13:00 – Task 4: Gerät vorbereitet, entsperrt, auf Oktober-Firmware
- **Ausgangszustand (adb):** Android 17, Build `CP2A.260705.006` (Juli), Patch 2026-07-05, Bootloader `slider-17.0-15199431`, Baseband `g5123b-145971-260414-B-15201439`, Slot `_a`, gesperrt, verifiedbootstate green. Seriennummer `SERIENNUMMER`.
- **adb + Virenscanner:** `adb` scheitert mit „protocol fault (couldn't read status): Connection reset by peer“, weil Virenscanner auch `localhost:5037` umleitet. Lösung: `export ADB_SERVER_SOCKET=localfilesystem:/tmp/adb-pixel6.sock`. Virenscanner lässt außerdem Ports 5555–5585 offen erscheinen → Phantom-„emulator-55xx offline“ → zusätzlich `export ANDROID_SERIAL=SERIENNUMMER`. fastboot ist nicht betroffen.
- **Factory-Image:** OTA bot noch nicht den neuesten Stand → Oktober-Image `oriole-cp3a.261005.002.a1-factory-1257b58e.zip` nach `stock/`, `sha256sum -c` → OK.
- **Befehl:** `fastboot flashing get_unlock_ability` → 1; `fastboot flashing unlock` (Nutzerfreigabe) → am Gerät bestätigt → `unlocked: yes`.
- **Befehl:** `stock/oriole-cp3a.261005.002.a1/flash-all.sh` (Nutzerfreigabe) → exit 0, 199 s, keine FAILED. Android startete bis zum Einrichtungsbildschirm → **Rückweg zu Stock-Android real getestet.**
- **Endzustand (fastboot):** Bootloader `slider-17.0-15681480`, Baseband `g5123b-145971-260721-B-15910359`, Slot `a`, `unlocked: yes`.
- **Boot-Stufe:** –
- **Nächster Schritt:** Task 5 (RAM-Boot mit Debug-Shell)

## 2026-10-12 12:52–13:10 – Task 5: RAM-Boot scheitert → Fehlersuche
- **Befehl:** `pmbootstrap flasher boot` (= `fastboot stage vendor_boot.img` + `fastboot boot boot.img`) → beide `OKAY`. Warnung: `config-postmarketos-gs101.aarch64 isn't configured properly (category:usb)` und `(category:hardening)`.
- **Ergebnis:** Display kurz schwarz, dann wieder Fastboot-Menü. Keine USB-Netzschnittstelle. USB-Gerätenummer wechselt (Re-Enumeration). Zweimal reproduziert.
- **`fastboot getvar all`:** `enter-reason: reboot bootloader` (kein Panic/Watchdog), Slot a successful, `slot-unbootable:b:yes`, `is-ramdump-mode:no`.
- **Unterscheidungstests (alle nur RAM, nichts geschrieben):**
  1. Original-Android `boot.img` per `fastboot boot` → **Android bootet**. RAM-Boot funktioniert also grundsätzlich.
  2. Original `vendor_boot.img` per `stage` + Original `boot.img` → **Android bootet**. `stage` funktioniert.
  3. **Unser pmOS-`vendor_boot.img`** per `stage` + Original `boot.img` → **zurück in Fastboot**, `enter-reason: reboot bootloader`. → Problem liegt im pmOS-`vendor_boot` (DTB), nicht im pmOS-Kernel.
- **DTB-Vergleich:** Original-`vendor_boot` enthält 2 DTBs (je ~268 KB) mit Root-Property `soc_id` = `0x9845000` bzw. `0x9845001`, compatible `google,gs101`. pmOS-DTB: 1 DTB (61761 B), `model = "Oriole"`, compatible `google,gs101-oriole google,gs101`, **kein `soc_id`**. Auch tensor-exynos/linux (tensor-master, MR-!9733-Commit) hat kein `soc_id` im DTS.
- **Referenz:** Debian-Wiki Pixel 6 (Mainline-Kernel) macht vor dem Flashen `fastboot oem disable-verification`, `oem disable-verity`, `oem ramdump disable` und **`fastboot erase dtbo`**. Port-MR !6728 nennt nur Flashen von boot + vendor_boot.
- **Hypothese:** Bootloader wendet die Android-DTBO-Overlays aus `dtbo_a` auf das Mainline-DTB an, das scheitert → `reboot bootloader`.
- **Boot-Stufe:** 0 (Bootloader übergibt nicht an den Kernel)
- **Nächster Schritt:** `fastboot erase dtbo` (Nutzerfreigabe nötig), dann RAM-Boot wiederholen. Rückweg: `dtbo.img` aus dem Factory-Image flashen.

## 2026-10-12 13:10–13:40 – Task 5: Ursache gefunden, Debug-Shell erreicht (Stufe 3)
- **Hypothese DTBO:** `fastboot erase dtbo` (Nutzerfreigabe, `dtbo_a` gelöscht) + RAM-Boot → **weiter Fastboot**. Widerlegt (allein nicht ausreichend). `dtbo_a` bleibt leer (Debian-Anleitung macht das ebenso; Rückweg: `fastboot flash dtbo stock/oriole-cp3a.261005.002.a1/dtbo.img`).
- **Hypothese soc_id:** Test-vendor_boot mit 2× pmOS-DTB + `soc_id` 0x9845000/0x9845001 (fdtput, mkbootimg mit identischen Parametern) → **weiter Fastboot** (2 s schwarz). Widerlegt.
- **Hypothese AVB (bestätigt):** `fastboot flash --disable-verity --disable-verification vbmeta …` scheitert in fastboot 37 mit „Failed to find AVB_MAGIC at offset: 0“ (obwohl `AVB0` an Offset 0 steht – fastboot-Fehler). Stattdessen Kopie `stock/vbmeta-noverify.img` erzeugt: Original-`vbmeta.img` mit Header-Feld `flags` (Offset 120, u32 BE) 0 → 3; genau 1 Byte Unterschied (sha256 `8fc242b7…`). `fastboot flash vbmeta stock/vbmeta-noverify.img` (Nutzerfreigabe) → OKAY.
- **Befehl:** `fastboot stage …/vendor_boot.img` + `fastboot boot …/boot.img` (unverändertes pmOS) → **bootet in die postmarketOS-Debug-Shell.** Host sieht `enp122s0u1u4u4` (USB `18d1:d001`).
- **ROOT CAUSE:** Pixel-Bootloader verweigert auch im entsperrten Zustand nicht passend signierte `vendor_boot`/`boot`-Images, solange `vbmeta` Verifikation verlangt → „reboot bootloader“. `vbmeta` mit flags=3 ist Pflicht (auch für den RAM-Boot).
- **VORFALL Host-Netz:** `nmcli device connect enp122s0u1u4u4` hat das unbenannte, an keine Schnittstelle gebundene Profil „Kabelgebundene Verbindung 1“ (statisch 192.0.2.1/23) auf die USB-Schnittstelle gezogen → Kabelverbindung `enp16s0` des Nutzers weg. Nutzer hat sie wiederhergestellt. Abhilfe (Nutzerfreigabe): `nmcli connection modify b04065a0-… connection.interface-name enp16s0`. **Regel: nie wieder `nmcli device connect` für das Handy.** Stattdessen: `nmcli device set enp122s0u1u4u4 managed no` + `sudo ip addr add 172.16.42.2/16 dev enp122s0u1u4u4` (flüchtig).
- **Ergebnis Stufe 3:** `ping 172.16.42.1` OK; Internet weiter über enp16s0.
- **Debug-Shell (telnet 172.16.42.1):** `Linux (none) 7.0.6-gs101 #1 SMP PREEMPT Thu May 14 05:18:10 UTC 2026 aarch64`; UFS: `sda` (27 Part.), `sdb` (10), `sdc`; RAM 7671 MB; `/sys/fs/pstore` fehlt; dmesg: `exynos5_usb3drd_phy … timed out waiting for PLL lock`, `exynos-clkout … failed with error -22`, UFS FAST G4 L2, `[pmOS-rd] Setting up USB gadget through configfs`, DHCP-Server 172.16.42.1 auf usb0.
- **Vom Bootloader angehängte cmdline:** `console=null exynos_drm.panel_name=samsung-s6e3fc3 tcpci_max77759.conf_sbu=0 ufs_pixel_fips140.* id_aa64mmfr1.vh=0 kvm-arm.mode=nvhe bootconfig`
- **Boot-Stufe:** 3 (Netzwerk) + Initramfs-Debug-Shell
- **Nächster Schritt:** Task 6 (Debug-Shell raus, Rootfs auf userdata, SSH)

## 2026-10-12 13:35–13:55 – Task 6: Rootfs auf userdata, SSH erreicht (Stufe 4)
- **Befehl:** pmaports `git revert` des Debug-Shell-Commits (`928140b044`) + pkgrel=2 (`f56eefd93e`); `pmbootstrap build --lax device-google-oriole`; `pmbootstrap install` (Nutzer). Export: `grep -a -c pmos.debug-shell` → 0/0; Pakete `device-google-oriole-6-r2`, `linux-postmarketos-gs101-7.0.6-r0`.
- **Fastboot-Modus aus der Debug-Shell:** Handy ließ sich per Taste nicht ausschalten. Lösung: Nutzer hält Lautstärke-runter, dann per telnet `reboot -f` → landet im Fastboot. (BusyBox-`reboot` kennt kein „bootloader“-Argument.)
- **Befehl:** `pmbootstrap flasher flash_rootfs` (Nutzerfreigabe) → `fastboot flash userdata` sparse 3 Teile, OKAY, 18 s.
- **Befehl:** RAM-Boot (`fastboot stage vendor_boot.img` + `fastboot boot boot.img`); Host: `nmcli device set enp122s0u1u4u4 managed no` + `sudo ip addr add 172.16.42.2/16 dev enp122s0u1u4u4`; Kabelverbindung unberührt.
- **Ergebnis:** `ssh user@172.16.42.1` (Schlüssel, BatchMode) → `Linux pixel6 7.0.6-gs101 #1 SMP PREEMPT Thu May 14 05:18:10 UTC 2026 aarch64`; `/etc/os-release`: **„Nura edge“** (postmarketOS heißt jetzt Nura); `/` = `/dev/loop0p2` 106,6 G, 597 M belegt; `usb0 172.16.42.1/16`.
- **systemd degraded:** `plymouth-start.service` (plymouthd stürzt ab – nur simplefb) und `systemd-firstboot.service` („Failed to set up standard input: No such device“ – Bootloader setzt `console=null`). Beide für Phase 1 harmlos.
- **Boot-Stufe:** 4 (Rootfs + SSH)
- **Nächster Schritt:** Task 7 (boot + vendor_boot dauerhaft flashen, Neustart-Test)

## 2026-10-12 13:57–14:05 – Task 7: dauerhaft geflasht, Neustart-Test bestanden
- **Fastboot aus pmOS:** Nutzer hält Lautstärke-runter, `ssh -t user@172.16.42.1 sudo systemctl reboot --reboot-argument=bootloader` → Fastboot, Slot a.
- **Befehl:** `pmbootstrap flasher flash_kernel` (Nutzerfreigabe) → `boot_a` (13516 KB) und `vendor_boot_a` (12480 KB) OKAY. `flash_vbmeta` bewusst NICHT ausgeführt (pmbootstrap würde ein leeres vbmeta schreiben; `vbmeta_a` = `stock/vbmeta-noverify.img` reicht).
- **Befehl:** `fastboot reboot` → bootet ohne Host-Eingriff; SSH OK, `uname -r` 7.0.6-gs101, up 0 min. Root-UUID in cmdline: `pmos_root_uuid=2a88815c-dfd3-4ed3-b335-d1bbde619948`.
- **Befehl:** Nutzer `ssh -t user@172.16.42.1 sudo reboot` → nach ~1 min SSH wieder OK, `journalctl --list-boots`: neuer Boot 14:00:31, `up 3 min`. systemd `degraded` (bekannt: plymouth, firstboot).
- **Host:** Kabelverbindung `enp16s0` blieb verbunden; nach jedem Anstecken/Neustart des Handys `nmcli device set enp122s0u1u4u4 managed no` + `sudo ip addr add 172.16.42.2/16 dev enp122s0u1u4u4`.
- **Boot-Stufe:** 4 – **Phase-1-Ziel erreicht** (SSH nach Neustart)
- **Nächster Schritt:** Task 8 (Skills)

## 2026-10-12 14:30–14:55 – Phase 2, Task 1: Phosh-Image gebaut
- **Befehl:** `pmbootstrap config ui phosh`; `pmbootstrap config extra_packages evtest,libinput-tools,mesa-utils`; Locale bleibt `en_US.UTF-8`; `scripts/virenscanner-workaround.sh`; Nutzer `pmbootstrap install` (Ziffern-PIN).
- **Problem:** 1. Install-Versuch bricht ab bei `(3/4) PREPARE INSTALL BLOCKDEVICE`: `umount …/chroot_rootfs_google-oriole/proc: das Ziel wird gerade benutzt` (exit 32); `pmbootstrap shutdown` scheitert ebenso an `…/chroot_native/mnt/rootfs_google-oriole/proc`. **Ursache:** laufendes **Backup-Backup** (Backup-Plan `baurechner`, sichert `/home/user`) las Dateien im gemounteten `/proc` der pmbootstrap-Chroots (`lsof` → Backup; Backup-Log: „error processing item …/rootfs_google-oriole/proc/…“). `fuser -m` auf proc ist irreführend (listet alle Prozesse).
- **Lösung (Nutzerfreigabe):** Backup per `sudo kill -INT 128410` sauber abgebrochen (Backup: exit 130, „signal interrupt received, cleaning up“); Backup gestoppt, Config gesichert (`/root/.config/Backup/config.json.bak.2026-10-12-14-45-10-pixel6`), Excludes `/home/user/.local/var/pmbootstrap` und `/home/user/Projekte/Pixel6/stock` ergänzt (modno 4), Backup gestartet; `pmbootstrap shutdown` → 0 Mounts.
- **Ergebnis:** 2. Install → DONE. `google-oriole.img` 3,07 GB; Pakete `postmarketos-ui-phosh`, `phosh`, `greetd-phrog`, `evtest`, `libinput-tools`, `mesa-utils`; **Bildschirmtastatur = `stevia`** (über `postmarketos-ui-phosh-default-osk` → `phosh-osk-stub`), nicht squeekboard; `greetd` enabled; neue `pmos_root_uuid=fd80e81d-16e8-4607-b7cb-096bbddb71fa`.
- **Nächster Schritt:** Task 2 (flashen)

## 2026-10-12 14:56–15:10 – Phase 2, Task 2+3: geflasht, Phosh läuft (Kriterien 1, 3)
- **Befehl:** Nutzer `ssh -t … sudo systemctl reboot --reboot-argument=bootloader` (Lautstärke-runter); Slot a; `pmbootstrap flasher flash_rootfs` (8 sparse-Teile, 55,7 s) + `flash_kernel` (boot_a, vendor_boot_a) OKAY (Freigabe „bereit“); `fastboot reboot` 14:56:41; `ssh-keygen -R 172.16.42.1`.
- **Ergebnis:** 14:57:08 USB-Netz (Initramfs-Gadget `18d1:d001`), 14:57:28 SSH ok; `greetd` active; Prozesse `phoc`, `phosh`, `phosh-osk-stevia`, `phosh-tour`; Session von `user` auf seat0 (Autologin + Sperre). Fehlgeschlagen nur bekannte Units (plymouth, firstboot; coredumpd übersprungen). **Phosh sichtbar nach < 1 min.** Nutzer konnte per PIN entsperren (Kriterium 3) → Touch funktioniert grundsätzlich (Kernel: `[ FTS ] … Press ID[0]`; phoc/libinput: „event processing lagging behind by 53ms, your system is too slow“).
- **Problem USB-Netz weg:** Nach dem Entsperren fragt `usb-moded-notify` nach dem USB-Modus; um 14:58:32 kam `set_mode(mtp_ffs_mode)` → Gadget auf MTP, USB-Netz/SSH weg. Nutzer wählte später „Developer“ → 15:02:37 Developer Mode. **Unter Phosh meldet sich das Gadget als `1d6b:0103` „NCM USB gadget (developer)“**, nicht `18d1:d001` – Schnittstelle daher per USB-Seriennummer `google,gs101-oriole` erkennen. **Regel: in der USB-Abfrage immer „Developer“ wählen.**
- **Problem Skalierung:** zu klein („wie Desktop“). Ursache: simpledrm meldet 285 mm × 635 mm → phoc wählt Skalierung 1. phoc liest `/etc/phosh/phoc.ini` statt `/usr/share/phosh/phoc.ini`, falls vorhanden (`phosh-session`). Test (Nutzer, sudo): `/etc/phosh/phoc.ini` mit `[output:Unknown-1] scale = 2.5`, `systemctl restart greetd` → **„Größe perfekt“**. Dauerhaft: pmaports-Commit `d0d0754e51` (device-google-oriole pkgrel 3 installiert `/etc/phosh/phoc.ini`), noch nicht gebaut/geflasht.
- **Nächster Schritt:** Task 4 (Touch mit evtest)

## 2026-10-12 15:10–15:20 – Phase 2, Task 4: Touch (Kriterium 2) ✅
- **Event-Gerät:** `fts` = `/dev/input/event1` (SPI `spi0.0`, `10d40000.spi`).
- **Befehl (Nutzer):** `ssh -t user@172.16.42.1 'sudo timeout 20 evtest /dev/input/event1 | grep -E "ABS_MT_POSITION|Min|Max"'`
- **Ergebnis:** ABS_MT_POSITION_X 0–1079, Y 0–2399; oben links (11, 44), unten rechts (1048, 2393) → **keine Kalibrierung nötig**. Wischen von oben (Schnellwahl) und von unten (App-Übersicht) funktioniert (Nutzer).
- **Bildschirmtastatur gestaucht:** Stevia `mobi.phosh.osk scaling` = `['auto-portrait','auto-landscape']` skaliert nach der falschen Panelgröße. Test: `gsettings set mobi.phosh.osk scaling "[]"` (per SSH mit `DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus`) → Tastatur richtig. Dauerhaft: pmaports-Commit `178c39ed14` (pkgrel 4, `/usr/share/glib-2.0/schemas/90_google-oriole.gschema.override`), noch nicht gebaut/geflasht.
- **Nächster Schritt:** Task 5 (Apps, Tippen, Leerlauf)

## 2026-10-12 15:10–15:35 – Phase 2, Task 5+6: Apps, Tippen, Leerlauf, Neuinstallation, Neustart, Deutsch ✅
- **Kriterium 4/5 (Nutzer):** Terminal (kgx), Einstellungen (gnome-control-center), Dateien (nautilus) starten (Prozesse per SSH sichtbar); Tippen per Stevia klappt. **Leerlauf:** Display wird dunkel, Power-Taste weckt Sperrbildschirm. **Leistung:** „etwas zäh“ – im Leerlauf 84 % idle, Trägheit durch Software-Rendering (llvmpipe), nicht CPU-Last.
- **Akkuanzeige falsch:** einzige power_supply ist `tcpm-source-psy-1-0025` (USB, online=1), upower meldet 0 %. Kein Akku-/Fuel-Gauge-Treiber → Roadmap B.
- **Neuinstallation mit pkgrel 4:** `pmbootstrap build --lax device-google-oriole` (r4 enthält `etc/phosh/phoc.ini` + `usr/share/glib-2.0/schemas/90_google-oriole.gschema.override`). 1. `install` scheitert: `mkfs.ext4 … /dev/installp2: No such device or address while trying to determine filesystem size` (Loop-Partition noch nicht bereit, Timing). `pmbootstrap shutdown` → 0 Loops/Mounts → 2. `install` DONE. Image: r4, `scale = 2.5`, `gsettings get mobi.phosh.osk scaling` = `@as []`, `pmos_root_uuid=e729c681-576d-43ae-b72b-75bd7455e6db`.
- **Befehl:** Fastboot (Nutzer), `flash_rootfs` + `flash_kernel` (Freigabe „bereit, flashen“), `fastboot reboot` 15:23:42 → Nutzer: […] (Skalierung + Tastatur ab Werk korrekt).
- **Host-Netz:** NetworkManager legte diesmal selbst „Kabelgebundene Verbindung 2“ (DHCP) für das Handy an → `172.16.42.2/24`; dank Bindung von Profil 1 an `enp16s0` unkritisch, Default-Route bleibt `enp16s0`. Erkennung: vor dem Entsperren meldet sich das Gadget als `18d1:d001` mit **Seriennummer `postmarketOS`**, nach Developer-Modus als `1d6b:0103` mit `google,gs101-oriole`.
- **Kriterium 6 + Deutsch (Nutzer):** `sudo localectl set-locale LANG=de_DE.UTF-8 && sudo localectl set-x11-keymap de && sudo reboot` → Neustart 15:32:13, SSH ok, `LANG=de_DE.UTF-8`, `X11 Layout: de`; Nutzer: Oberfläche deutsch, QWERTZ.
- **Hinweis:** Die Locale ist nur auf dem Gerät gesetzt; nach jeder Neuinstallation erneut `localectl` ausführen (pmbootstrap 3.12.0 kann `de_DE` nicht).
- **Ergebnis:** Alle 6 Erfolgskriterien von Phase 2 erfüllt.

## 2026-10-12 19:10–20:27 – Phase 3: Kernel 7.3 mit Akku-Treibern (Laptop `x1`)
- **Kernel:** MR !9733 (6 Commits, `tensor-master` `e8f42849`, 7.3-rc6) per cherry-pick auf `local/oriole`; `local:`-Commit `bb15688e1d`: `BATTERY_MAX17042=y`, `CHARGER_MAX77759=y`, `TYPEC_TCPCI_MAXIM=y`, pkgrel 1. Build `pmbootstrap build --lax linux-postmarketos-gs101` auf `x1`: 53 min, OK. Paket geprüft: alle drei in `modules.builtin`, DTB enthält `fuel-gauge@36` (`maxim,max77759-fg`).
- **Install-Hürden (Netz, nicht Kernel):** (1) `so:libsimdutf.so.35` fehlt für `vte3-gtk4-r2` – Alpine edge mitten im Rebuild, `cdn.alpinelinux.org` hinkte hinterher → `pmbootstrap config mirrors.alpine https://dl-cdn.alpinelinux.org/alpine/`. (2) apk-Download von `mozjs` hing >200 s (Handy-Hotspot) → apk-Prozess beendet. (3) `postmarketos-mkinitfs-2.12.0-r0: HTTP 404` – Rootfs-Chroot nutzt eigenen, veralteten Index (`…/postmarketos/main`), `pmbootstrap update` frischt nur `…/master` auf → `pmbootstrap chroot -r -- apk update`. Danach `install` DONE.
- **Image geprüft:** Kernel 7.3-r1, Module `7.3.0-rc6-gs101`, Gerätepaket 6-r4, `pmos_root_uuid=66b8b526-…` passt; authorized_keys = Laptop-Schlüssel `laptop` + neu `~/.ssh/pixel6` (ohne Passphrase, nur fürs Handy). Schlüssel des Baurechners fehlt → dort `ssh-copy-id` nötig. Image-Loop braucht `losetup -b 4096 -P` (4k-Sektoren).
- **Befehl (Freigabe „flashen“):** `fastboot getvar current-slot` = a; `pmbootstrap flasher flash_rootfs` (56 s) + `flash_kernel`; `fastboot reboot` 20:24:50. SSH nach ~10 s Gadget, `uname -r` = `7.3.0-rc6-gs101`. Fehlgeschlagene Units nur die bekannten (plymouth, firstboot).
- **Ergebnis Akku/Laden:** power_supply `max170xx_battery` (Battery: 99 %, 4,29 V, 22,0 °C, Health Good, 9 Zyklen, CHARGE_FULL 3,14 Ah), `max77759-charger` (Eingangsstrom 1,5 A, 4,3 V / 2,27 A Standard), `tcpm-source-psy-1-0025` (online, 5 V/1,5 A Type-C). Laden: Lader wechselt `Charging`↔`Full` (Ladeende bei 99 %), Akkustrom pendelt um 0 → System läuft vom USB-Strom. Akku-`status` selbst = `Unknown` (Gauge kennt den Lader nicht), UPower leitet trotzdem `fully-charged` ab.
- **UPower:** 99 %, `battery-full-charged-symbolic`; Config `CriticalPowerAction=HybridSleep`, aber `GetCriticalAction` = **`PowerOff`** (HybridSleep/Hibernate „na“) → Kriterium 6 ohne Änderung erfüllt. Schwellen 20/5/2 %.
- **Offen:** Sichtprüfung Phosh/Touch/Tastatur + Akkuanzeige (Nutzer), Entladetest (Kabel ~15 min ab), Ausschalten mit 7.3 prüfen (Befund vom Baurechner: 7.0.6 geht bei `shutdown` nicht aus), Deutsch per `localectl`.

## 2026-10-12 20:30–21:15 – Phase 3: Ausschalten repariert, Abnahme ✅
- **Sichtprüfung (Nutzer):** Prozentanzeige stimmt, Phosh/Touch/alles gut. Ladestand sank bei Kabel-ab-Phasen (99 → 96 → 95 %) und Laden läuft am Kabel → Kriterien 1–5 erfüllt (Entladetest nur beiläufig, nicht als 15-min-Test).
- **Befund:** Ausschalten geht auch mit 7.3 nicht (Gerät bleibt an, danach per SSH nicht erreichbar).
- **Ursache:** DT `gs101.dtsi` hat `syscon-poweroff` (PMU `0x3e9c` PAD_CTRL_PWR_HOLD, Bit 8 → 0), pmOS-Config aber `# CONFIG_POWER_RESET_SYSCON_POWEROFF is not set` (arm64-defconfig: `=y`). Übrig blieb nur PSCI SYSTEM_OFF, das auf dem Pixel nicht ausschaltet.
- **Änderung:** `local:`-Commit `05474644c6` (Laptop) / `08e416bfed` (Baurechner, Branch `local/x1-akku`): `CONFIG_POWER_RESET_SYSCON_POWEROFF=y`, pkgrel 2. Build auf dem Baurechner (per SSH in dessen tmux): Quell-Download ~10 min, Kompilieren ~7 min (24 Kerne); Laptop-Neubau abgebrochen.
- **Einspielen ohne Neuinstallation:** `.apk` per scp aufs Handy; Nutzer `sudo apk add --no-network --allow-untrusted …` (1. Versuch ohne `--no-network` scheiterte an „DNS: transient error“); `boot-deploy` erzeugte `/boot/boot.img` + `vendor_boot.img` (21:05, `pmos_root_uuid` unverändert) → per scp geholt, sha256 gleich.
- **RAM-Test:** `fastboot stage vendor_boot.img && fastboot boot boot.img` → `#3-postmarketOS … 18:54:56 UTC`, Treiber `syscon-poweroff` an `17460000.system-controller` gebunden. Nutzer schaltet über Phosh aus → **Gerät geht aus**.
- **Befehl (Freigabe „flashe“):** `fastboot flash boot_a` + `vendor_boot_a` (getestete Images), `fastboot reboot` → bootet `#3`, Akku 95 %.
- **Ergebnis:** Phase 3 abgeschlossen. Offen: Deutsch per `localectl` (Nutzer), Zusammenführen mit Branch `phase3` vom Baurechner.

## 2026-10-12 21:15–21:58 – Phase 4: GPU (Mali-G78) – Zwischenstand
- **Kernel r3** (`local:` panfrost G78: `GPU_MODEL(g78, 0x9002)` – panfrost maskiert 0x9202 → 0x9002; Features = g57, Errata 9435 + TTRX_2968_TTRX_3162). Build Baurechner ~1 min (ccache). Per apk installiert, **nur RAM-Boot** (`boot_a` = r2!). Log: `mali-g78 id 0x9202 major 0x0 minor 0x1`, `shader_present=0x779fff` (20 Kerne), `/dev/dri/renderD128`; panfrost = card0, simpledrm jetzt **card1**.
- **Mesa-Fork** `temp/mesa` 26.2.4-r101 (Alpine r1 + eigener Patch: Modell G78 (9,2,2), Quirk `no_crc` = keine Transaction Elimination). Hürden: (1) `rustc` fehlt bei crossdirect → aarch64 ohne rusticl/NVK; (2) pmbootstrap liest makedepends aus `case`-Blöcken nicht → clang23-dev/libclc-dev/spirv-llvm-translator-dev in Haupt-makedepends. Build Baurechner 9 min. Auf dem Gerät installiert (mesa, -dri-gallium, -egl, -gbm, -gl, -gles r101). Rückweg: Alpine r1 liegt im Laptop-Cache `~/.local/var/pmbootstrap/cache_apk_aarch64`.
- **Ergebnis:** `eglinfo` → „Mali-G78 MC20 (Panfrost)“. glmark2 (Teilstrecke, 1080×2400): **296 statt 49 (llvmpipe)**. phoc nutzt GPU (`EGL driver name: panfrost`, GLES2-Renderer über kmsro/simpledrm) → Nutzer: […], aber **viele Darstellungsfehler**.
- **GPU-Fehler:** `DATA_INVALID_FAULT`, `INSTR_INVALID_ENC`, `TILE_RANGE_FAULT`, `JOB_BUS_FAULT`, `IMPRECISE_FAULT`, Page fault VA 0, sched timeouts/Resets. glmark2: build 0, texture/shading/bump je 1–3, refract 40–50 Fehler.
- **Ausgeschlossen:** PAN_MESA_DEBUG `noafbc`, `linear`, `notiler`, `sync` (Absturz) – keine Besserung. `panfrost.transparent_hugepage=0` (per umgepacktem vendor_boot, `scratchpad/vendor_boot-nothp.img`) – keine Besserung. Mesa-Kernmaske (lückenhaft) wird korrekt behandelt (`core_id_range` = höchstes Bit).
- **Verdacht/nächste Schritte:** Kohärenz/Busattribute: panfrost schreibt `GPU_COHERENCY_ENABLE` (0x304) nie; DT ohne `dma-coherent` → COHERENCY_NONE. Android-DT der gs101-Mali (kernel/devices/google/gs101, Zweige android-gs-raviole-*) auf `system-coherency`/`dma-coherent`/Quirks prüfen; Register 0x300/0x304 auf dem Gerät auslesen (devmem, root); dann gezielter Test mit `dma-coherent` + Setzen von COHERENCY_ENABLE. Außerdem tBEx-Features `FLUSH_INV_SHADER_OTHER`/`L2_CONFIG` (panfrost kennt sie nicht).

## 2026-10-12 ~22:30–22:50 – Gerät „geht nicht mehr an“ → Ursache: Suspend
- **Beobachtung (Nutzer):** Nach dem Heimweg (Kabel ab 21:56) ließ sich das Handy nicht einschalten, auch nicht am Ladekabel. Hard-Reset (Power lange halten) → bootet r2 (geflashter Kernel), Akku **89 %**.
- **Erste Deutungen falsch:** „Akku leer“ (beruhte auf falschen `dmesg -T`-Zeiten nach Laptop-Standby) und „GPU-Hänger“.
- **Ursache (Journal Boot -1):** 22:18:25 `[sleep-monitor-systemd] system is about to suspend` → `PM: suspend entry (deep)` → keine weiteren Einträge. **Suspend-to-RAM auf gs101 kommt nicht zurück.** Ausgelöst durch GNOME/Phosh-Leerlauf-Suspend im **Akkubetrieb** (~20 min) – erst seit Phase 3 möglich, weil das System jetzt einen Akku erkennt. Betrifft jeden Kernel (r2 ebenso).
- **GPU-Fehler im selben Boot:** 97 (bis 21:56), unabhängig vom Ausfall.
- **Abhilfe:** `/etc/systemd/sleep.conf.d/90-pixel6-kein-suspend.conf` mit `AllowSuspend=no`, `AllowHibernation=no`, `AllowHybridSleep=no`, `AllowSuspendThenHibernate=no`; dauerhaft ins Gerätepaket (pkgrel 5).
- **Regeln ab jetzt:** GPU-Experimente nur am Kabel. Zeitstempel mit `journalctl -o short-iso`, nicht `dmesg -T`. Suspend erst wieder zulassen, wenn Aufwachen nachgewiesen ist (eigene Roadmap-Aufgabe).

## 2026-10-12 22:50–23:30 – Phase 4: GPU-Fehler behoben, Streifen eingegrenzt
- **Ursache der GPU-Fehler gefunden:** `gs101_data` in panfrost setzt `GPU_QUIRK_FORCE_AARCH64_PGTABLE` nicht (alle anderen Valhall-JM, z. B. mt8192, schon) → G78 lief mit LPAE-Seitentabellen. Android kbase nutzt immer `AS_TRANSCFG_MODE_AARCH64_4K` (Recherche Android-Quellen: kernel/devices/google/gs101 `gs101-gpu.dtsi` – kein `dma-coherent`, COHERENCY_NONE; keine SysMMU, aber S2MPUs). **Kernel r4** (Quirk ergänzt): glmark2 komplett (33 Szenen) **Score 241, 0 GPU-Fehler** (vorher Dutzende je Lauf).
- **Streifen in Phosh (bleiben nach Animationen stehen), 0 GPU-Fehler:** `PHOC_DEBUG=damage-whole` (über `~/.phoshdebug`, wird von phosh-session gelesen) ändert nichts → kein Damage-Tracking-Problem, sondern CPU-Cache: simpledrm liest den von der GPU beschriebenen kmsro-Dumb-Buffer über eine gecachte Abbildung.
- **Kernel r5:** lokaler Patch `0002-drm-simpledrm-write-combine.patch` (`gem_create_object` mit `map_wc = true`, wie vgem). Ergebnis (Nutzer): Streifen nur noch in der App-Übersicht, Oberfläche „ein bisschen laggy“ (vermutlich langsames Lesen aus WC-Speicher beim Kopieren in den Framebuffer).
- **Nebenbefund apk:** `apk add` scheitert mit „Unable to lock database“, wenn `apk-polkit-server` (gnome-software) ohne Internet in einer Aktualisierung hängt → `sudo pkill -f apk-polkit-server`, dann installieren.
- **Stand Gerät:** r5 nur RAM-Boot, geflasht ist r2; Mesa r101; Suspend gesperrt.
- **Nächste Schritte:** (1) statt WC: gecachte Abbildung + gezielte Cache-Invalidierung (`dma_sync_sgtable_for_cpu`) vor dem Kopieren → schneller; (2) Streifen in der App-Übersicht (Fensterminiaturen, CPU-Readback von GPU-Puffern) untersuchen.

## 2026-10-13 07:40–10:00 – Phase 4: simpledrm gecacht + gezielte Cache-Invalidierung (Baurechner)
- **Übernahme:** Repo auf `main` (Laptop-Stand `ebbba31`), pmaports `local/x1-akku` inhaltlich identisch mit `patches/pmaports/` (Baum-Hash nach `git am` gleich).
- **Kernel r6:** Patch `0002-drm-simpledrm-write-combine.patch` ersetzt durch `0002-drm-sysfb-cache-sync.patch`: kein `map_wc` mehr (gecachte Abbildung); in `drm_sysfb_plane_helper_begin_fb_access` sg_table per `drm_gem_shmem_get_pages_sgt` (unter Reservierungssperre wie vmap), in `atomic_update` je Damage-Rechteck nur die betroffenen Zeilen per `dma_sync_single_range_for_cpu(…, DMA_FROM_DEVICE)` invalidieren. simpledrm setzt DMA-Maske 64 Bit – sonst swiotlb-Bounce bei RAM über 4 GiB, dessen Rückkopie GPU-Daten überschreiben würde. pmaports `af3dc0fad9`.
- **Build:** `pmbootstrap build --lax linux-postmarketos-gs101` in tmux `pixel6-build` (~1 min dank ccache). SSH vom Baurechner: Host-Key nach Laptop-Neuinstallation neu, Schlüssel `id_ed25519` per `ssh-copy-id -i` (muss im echten Terminal laufen, `!` hat kein TTY für die Passwortabfrage).
- **r6 RAM-Boot (08:12):** 0 GPU-Fehler; Nutzer: flüssiger als r5, Streifen nur noch in der App-Übersicht (wie r5).
- **Fehlversuche App-Übersicht:** `PAN_MESA_DEBUG=noafbc` (wirkte nachweislich in phoc/phosh/kgx) – keine Änderung; kgx mit `GSK_RENDERER=cairo` – keine Änderung (→ nicht der Client, sondern phocs Vorschau-Pfad `phoc_renderer_render_view_to_buffer`: Render in Allocator-Puffer = simpledrm-Dumb-Buffer, dann `wlr_texture_read_pixels`); r7 (Userspace-mmap WC) – keine Änderung; `PAN_MESA_DEBUG=sync` – keine Änderung.
- **Durchbruch:** pixelgenauer Screenshot über phosh (`gdbus call --session --dest org.gnome.Shell.Screenshot --object-path /org/gnome/Shell/Screenshot --method org.gnome.Shell.Screenshot.Screenshot false false /tmp/x.png`; `grim` geht mit phoc nicht: „no supported format“). Fehler = **exakt 16 Pixel × 1 Zeile = 64 Byte = eine Cache-Zeile**, Inhalt Null (transparent).
- **Ursache:** Der Kernel nullt neue shmem-Seiten über den CPU-Cache (schmutzige Zeilen); `drm_gem_map_dma_buf` bildet für den Importeur (panfrost) mit `DMA_ATTR_SKIP_CPU_SYNC` ab → kein Clean. GPU schreibt ins RAM, später verdrängt die CPU die schmutzigen Null-Zeilen darüber. Erklärt auch, warum WC (r5) nicht half.
- **Kernel r8** (pmaports `32773d8694`): simpledrm-`pin` (beim Attach, unter Reservierungssperre) bildet die Seiten einmal mit `DMA_TO_DEVICE` ab → Cache-Clean. Plus r6 (gecacht + Invalidierung je Damage-Zeile) und r7 (Userspace-mmap WC). **Ergebnis:** Fehlpixel im Vorschau-Terminal 43 456 → **0** (Screenshot-Auswertung), 0 GPU-Fehler.
- **Stolperfalle Kernel-Tausch ohne Installation:** r8-Kernel in r6-`boot.img` eingesetzt (mkbootimg), Rootfs hatte r7-Module → `failed to validate module [...] BTF` → u. a. USB-Gadget-Module fehlen → Handy erscheint gar nicht am USB (sieht aus wie Hänger). Bei r7 ging der Tausch nur zufällig gut. **Immer das Paket installieren** und die vom Handy erzeugten Images booten.
- **Stolperfalle `pkill -f`:** `sudo pkill -f apk-polkit-server` in `ssh '…'` trifft die eigene Shell (Befehlszeile enthält das Muster) → Sitzung beendet, `apk add` lief nie. Richtig: `pkill -f "[a]pk-polkit-server"`. gnome-software startet apk-polkit-server neu → vorher `pkill gnome-software`.
- **USB-Netz-Aussetzer:** zweimal brach `scp` von `/boot/*.img` mitten drin ab (Ping weg, Gadget bleibt angemeldet), nach ~1–2 min wieder da. Ursache offen; Dateien einzeln mit `timeout` holen und `sha256sum` vergleichen.
- **Stand Gerät:** r8 installiert und RAM-gebootet, geflasht ist weiterhin r2. Mesa r101, Suspend gesperrt.

## 2026-10-13 10:00–10:20 – Phase 4: GPU-Takt (Ruckeln)
- **Befund:** Nutzer: r8 „immer noch ziemlich ruckelig“. glmark2 offscreen (ohne Display-Kopie) nur texture 246 / phong 237 / refract 26 FPS, glmark2 dabei 2 % CPU → GPU-gebunden. DT: GPU hängt an `ext_24_5m` (panfrost meldet 24,6 MHz), devfreq bricht ab („More than 1 supply is not supported yet“). `clk_summary` (sudo): ACPM-Takt **g3d = 151 MHz** (unterste Stufe), g3dl2 151 MHz, **mif 421 MHz**, int 200 MHz, disp 400 MHz.
- **r9** (`0003-dts-gs101-gpu-acpm-takt.patch`): GPU-`clocks` = `<&acpm_ipc GS101_CLK_ACPM_DVFS_G3D>`, `assigned-clock-rates` 572 MHz → panfrost meldet 572 MHz, clk_summary g3d 572 MHz. glmark2 **unverändert** (205/257/23).
- **r10:** zusätzlich g3dl2 572 MHz und MIF 1716 MHz per `assigned-clocks` im GPU-Knoten (Messversuch). glmark2 offscreen **688/621/64** (Score 456), onscreen Score 447 (vorher 206), 0 GPU-Fehler, Akku 22 °C. Nutzer: […]. Engpass war der Speicher-/L2-Takt.
- **Nachteil:** MIF fest auf 1716 MHz kostet im Leerlauf Akku → Regelung (devfreq für G3D/G3DL2, MIF-Anforderung nur bei GPU-Last) als eigene Aufgabe.
- **Hinweis:** glmark2 direkt nach dem Boot liefert keine Werte, solange die Phosh-Sitzung noch startet.
- **Stand Gerät:** r10 installiert und RAM-gebootet, geflasht ist weiterhin r2.

## 2026-10-13 10:20–10:35 – Phase 4: GPU-Taktregelung (devfreq)
- **Quelle der Stufen:** Android `kernel/devices/google/gs101` (Zweig `android-gs-raviole-6.1-android16`) `dts/gs101-gpu.dtsi`: `gpu0` = G3DL2, `gpu1` = G3D, `gpu_dvfs_table_v2` mit 12 Paaren (G3D 151…848 MHz ↔ G3DL2 302…996 MHz), MIF-Mindestwert 845 MHz nur in den obersten 3 Stufen (unter Android regelt MIF sonst eine eigene devfreq), Android-Grenzen min 250/max 800 MHz.
- **Kernel r11** (pmaports `99a8974dcd`): DT-Patch 0003 neu – GPU-`clocks` = ACPM G3D/G3DL2/MIF mit `clock-names = "core", "l2", "mif"`, `operating-points-v2` mit 9 Stufen 151–572 MHz (ohne Spannungen; Stufe 151 `opp-suspend`, damit beim Runtime-Suspend der GPU auch L2/MIF herunterfallen). Neuer Patch `0004-panfrost-devfreq-gs101.patch`: devfreq trotz mehrerer Versorgungen für `google,gs101-mali` (keine OPP-Regler, Spannung macht ACPM); nach jedem Stufenwechsel L2 nach Android-Tabelle und MIF nach eigener Zuordnung (≥572 → 1716, 471/510 → 1352, 351/400 → 1014, 251/302 → 845, ≤202 → 421 MHz). Obergrenze vorerst 572 MHz (getestet; keine GPU-Temperaturüberwachung).
- **Ergebnis:** `/sys/class/devfreq/1c500000.gpu`, Regler `simple_ondemand`. glmark2 onscreen: sofort 572 MHz, Score **488** (r10 fest: 447), danach zurück auf 151 MHz, 25 Wechsel, 0 GPU-Fehler. Leerlauf laut `clk_summary`: g3d 151, g3dl2 302, mif 421 MHz (= Ausgangswerte) → kein Mehrverbrauch im Leerlauf.
- **Stand Gerät:** r11 installiert und RAM-gebootet, geflasht ist weiterhin r2.

## 2026-10-13 10:29 – r11 dauerhaft geflasht, Phase 4 abgeschlossen
- **Nutzer:** […] (Freigabe). Prüfsummen der vom Handy erzeugten Images geprüft, Slot `a`.
- **Befehl:** `fastboot flash boot_a boot.img && fastboot flash vendor_boot_a vendor_boot.img && fastboot reboot` (boot sha256 `08a19de4…`, vendor_boot `9eaa0fa9…`) → OKAY.
- **Normaler Boot aus dem Flash:** `#12-postmarketOS` (r11), devfreq `simple_ondemand`, Leerlauf 151 MHz, 0 GPU-Fehler, Akku 100 %.
- **Offen (eigene Aufgaben):** GPU-Obergrenze über 572 MHz erst mit Temperaturüberwachung; USB-Netz-Aussetzer bei großen Übertragungen; Suspend weiterhin gesperrt.

## 2026-10-13 10:30–11:30 – Akku: Verbrauch über Nacht
- **Anlass (Nutzer):** über Nacht ohne Kabel 93 % → 13 % (07:30).
- **upower-Verlauf** (`/var/lib/upower/history-*.dat`): konstant ~1,2 W die ganze Nacht (1 % alle 6 min), kein Suspend (gesperrt). 07:28 13 % → nach Neustart 08:13 **42 %** ohne Laden.
- **Fuel Gauge falsch kalibriert:** `charge_full_design` 3000 mAh (Register `DesignCap`, vom Bootloader/Android hinterlassen), Pixel 6 hat ~4500 mAh. Strommessung stimmt (integrierte Nachtladung passt zum echten Verlust 93 → ~42 %), nur die Kapazität ist falsch → Prozent fallen ~1,5× zu schnell.
- **Messmethode:** Logger-Skripte auf dem Handy (`~/stromlog.sh`, `~/stromtest.sh`, `~/stromkurz.sh`, `~/paneltest.sh`) per `systemd-run` (überleben das Abziehen), `current_now` alle 5 s im Akkubetrieb, danach per SSH auswerten.
- **Ergebnisse (r11, Display aus = schwarz):** Grundlast 342 mA (1,44 W); Display an +40 mA. CPU-Kerne 4–7 bzw. 1–7 offline: unverändert (344/346 mA); phoc/phosh angehalten: unverändert (343 mA) → CPU/Prozesse sind nicht die Ursache (Kerne schlafen ~90 % im tiefsten Zustand).
- **Ursache Teil 1:** `clk_ignore_unused regulator_ignore_unused` aus `kernel-cmdline.conf` des Gerätepakets → unbenutzte Takte und Schienen (PCIe ×4, NFC, UDFPS, Prox) blieben an. Ohne beide Optionen (Test über bearbeitetes `/usr/lib/kernel-cmdline.d` + `mkinitfs`, RAM-Boot): Display läuft weiter (simple-framebuffer hält vci/vddi), 326 mA (−16 mA).
- **Kernel r12 + Gerätepaket r6** (pmaports `b01e68c1f1`): Optionen entfernt; neuer Patch `0005-max17042-kapazitaet-oriole.patch`: DT `simple-battery` 4524 mAh + `monitored-battery` am Gauge, Treiber schreibt einmalig (bei >10 % Abweichung) DesignCap/FullCapNom/FullCap/FullCap0 = 4524, dQacc = /32, dPacc = 44138/32, RepCap/MixCap aus VFSOC. Boot-Log: „Kapazität 3000 -> 4524 (Register), Ladestand aus VFSOC 95 %“.
- **Panel-Versuch (r12):** Grundlast 313 mA; `simple-framebuffer` gelöst (→ `vci_disp` aus) 237 mA → Panel (schwarz, nie wirklich aus) ≈ 76 mA. Rest ~240 mA: Display-Controller (liest weiter 60 Hz aus dem RAM) und übrige SoC-Blöcke ohne Suspend.
- **Stand Gerät:** r12 + Gerätepaket r6 installiert und RAM-gebootet, Bildschirm nach Versuch dunkel (Neustart nötig). Geflasht ist r11.

## 2026-10-13 11:31 – r12 dauerhaft geflasht
- **Freigabe Nutzer:** […]. `fastboot flash boot_a/vendor_boot_a` (boot `3fcde08e…`, vendor_boot `bd377adf…`), Slot a → OKAY. Boot `#13` (r12), `ignore_unused` 0×, GPU 151 MHz, Anzeige 96 %, Design 4524 mAh.
- **Befund:** „Kapazität 3000 -> 4524“ erscheint bei jedem Boot erneut → Bootloader schreibt DesignCap bei jedem Start zurück. Der Patch korrigiert zuverlässig, setzt aber jedes Mal RepCap aus VFSOC neu (Lernen über Neustarts geht verloren). Offen.
- **Nächstes:** Nutzer will echten Display-Treiber (eigene Sitzung, max effort) → Übergabe `docs/phase5-display-uebergabe.md`.

## 2026-10-13 11:40 – Phase 5: Register-Auslesen → Kernel-Panik (PMU)
- **Ziel:** Bootloader-Zustand der Anzeigekette (DECON/DSC/DPP/DSIM/SysMMU) lesend erfassen, als Grundlage für die Phase-5-Spec. Skript `scripts/dpu-regdump.py` (Python, `mmap` auf `/dev/mem`, nur 32-Bit-Lesezugriffe), per `sudo` vom Nutzer gestartet.
- **Ergebnis:** Gerät hing sofort beim ersten Block `PMU_PD_DPU` (`0x17462200`), kein Ping/SSH mehr → Hard-Reset nötig.
- **Ursache:** Das gs101-PMU ist auch **lesend** nur per SMC zugänglich (Mainline `exynos-pmu.c`: `tensor_sec_reg_read`); ein direkter Non-Secure-Zugriff erzeugt einen Bus-Fehler → Panik. `CONFIG_PANIC_TIMEOUT=0` → kein automatischer Neustart.
- **Konsequenz:** PMU aus dem Skript entfernt; Blöcke werden vor dem Lesen angekündigt und per `fsync` gesichert; unsichere Blöcke (CMU/SYSREG) zuletzt. Regel: vor `/dev/mem`-Zugriffen prüfen, ob Mainline den Block per SMC anspricht.
- **11:55 zweiter Lauf** (ohne PMU): DECON0/1/2, DECON_WIN, DECON0_WINCON, DECON_SUB (DSC/DSIMIF), DSIM0/1, DCPHY gelesen und gesichert; beim Block **`SYSMMU_DPU0` (0x1C100000) hing das Gerät erneut** → Hard-Reset. SysMMU-Blöcke aus dem Skript entfernt.
- **12:00 dritter Lauf:** DECON…DCPHY erneut, dazu DPU_DMA/DPP L0–L5 gelesen und gesichert; beim Block **`CMU_DISP` (0x1C200000) hing das Gerät** → Hard-Reset. CMU_DISP aus dem Skript entfernt. Fazit: DECON, DECON_SUB, DSIM, DCPHY, DPU_DMA, DPP sind non-secure lesbar; PMU, SysMMU-DPU und CMU_DISP nicht.
- **Befund Bootloader-Zustand** (Dumps unter `docs/phase5/2026-10-13-regdump-*.txt`):
  - DECON0: `GLOBAL_CON` 0x113 = an, läuft, **Command-Mode**; `TRIG_CON` 0x3061 = HW-Trigger vom Panel-TE, unmaskiert → jedes TE überträgt ein Bild (Bildzähler ~60/s). Der Bootloader selbst lässt 0x3070 (maskiert) – erst `soc-google-gs101` (`00-enable-fb.sh`, `devmem2 0x1c300030 w 0x3061` im Initramfs) schaltet das Dauer-Auslesen ein.
  - Fenster 5 aktiv (Kanal 0 = DPP L0), Vollbild 1080×2400; DATA_PATH 0xB1; DSC0+DSC1 an, Slices 2×540, PPS identisch mit `PPS_SETTING` des Android-Panel-Treibers.
  - DPU_DMA L0: `BASEADDR_Y8` = **0xFAC00000 (physisch → SysMMU umgangen)**, Format 0 (BGRA8888), 1080×2400, Master/Slave non-secure. L1–L5 aus.
  - DSIM0 aktiv (4 Lanes, Kompression an, RESOL 2400×360), DSIM1 Reset-Werte; D-PHY-PLL an (PLL_CON0 0x1202, K 0x4AAB, M 0xB6).
- **Upstream-Recherche:** kein gs101-Display-Treiber, pmdomain-Serie (v8, März 2026) nicht gemergt, kein CMU_DISP, SysMMU v8 nicht unterstützt. Out-of-tree: M8 `gs101-mainline` (7.2, Übernahme-Treiber DECON/DPP/DSIM + Panel, kein echtes Panel-Aus) – nur Referenz.
- **Entscheidung Nutzer:** Phase 5 = **Volltreiber (Downstream-Port)**, nicht nur Übernahme.

## 2026-10-13 12:57–13:03 – Phase 5a, Aufgabe 1: Ausgangswerte r12
- **Gerät:** r12 (`#13-postmarketOS`), Akku 96 %, Messung mit `~/stromkurz.sh` (Akkubetrieb, 5-s-Takt, Kabel gezogen).
- **A – Display schwarz (Phosh-Blank, Panel an):** 22 Werte, Mittel **321 mA** (früher 313 mA).
- **B – Display an, Stillstand (Startbildschirm):** 24 Werte, Mittel **318 mA** – praktisch wie A: das AMOLED-Panel läuft in beiden Fällen voll, dunkler Inhalt kostet kaum mehr als Schwarz.
- **Bildrate der Dauerübertragung:** wird in Aufgabe 3 ohne root über `frame_count` (sysfs) gemessen statt per `devmem2`.

## 2026-10-13 13:06–13:20 – Phase 5a, Aufgabe 2+3: Helfer (KUnit) und Bausteine, r13 RAM-Boot
- **Kernel-Arbeitsbaum** `linux/` (Tarball `e8f42849` + Patches 0001–0005, Tag `gs101-basis`). KUnit (arm64/QEMU, LLVM): erst 12 fehlende Symbole (rot), dann **11/11 Tests grün**.
- **r13** (pmaports `d1e1ebc902`): Patches `0006-drm-gs101-display` (Bausteine DECON/DPP/DSIM), `0008-dts-gs101-display` (Knoten `decon0`/`dpp0`/`dsim0`); `CONFIG_DRM_GS101=m`. Gerätepaket **r7**: `cma=128M`, phoc `[output:DSI-1] scale = 2.5`. Installiert per apk, Images vom Handy geholt (sha256 gleich), **RAM-Boot** (`fastboot stage`/`boot`).
- **Ergebnis:** `gs101-dpp: DPP L0 Version 0x06010000/0x06010000 übernommen, Bild bei 0xfac00000`, `gs101-decon: DECON0 Version 0x06010000 übernommen (TRIG_CON 0x00003061)`, `gs101-dsim: DSIM0 Version 0x02060000 übernommen (Command-Mode)`. **CMA 128 MiB bei 0xf0800000** (< 4 GiB). Bildzähler (`/sys/bus/platform/devices/1c300000.display-controller/frame_count`, ohne root) +301 in 5 s = **60 Bilder/s Dauerübertragung** (Hook). debugfs `gs101-drm/{decon,dpp,dsim}` = Werte wie im Dump. Bild und Touch unverändert.
- **Stand:** r13 RAM-gebootet, geflasht ist r12.

## 2026-10-13 13:17–13:34 – Phase 5a, Aufgabe 4: DSI-Host + Panel-Treiber, r14 RAM-Boot
- **r14** (pmaports `c6932ae747`): DSIM als DSI-Host (HS-Befehle über SFR-FIFOs, DCS-Lesen per BTA/RX-FIFO), Panel-Treiber `panel-samsung-s6e3fc3` (Übernahme: hält VCI/VDDI ab Probe, Reset als Ausgang high), Backlight `s6e3fc3` 0–2047, debugfs-Testschalter `panel-s6e3fc3/power`. Host-Übersetzung W=1 ohne Warnungen, KUnit 11/11.
- **Start-Reihenfolge (monoton):** Rootfs 14,7 s → gs101-drm 15,8 s → Panel 16,0 s → greetd 17,0 s (Uhrzeit-Sprung im Journal ist nur Zeitverschiebung).
- **DCS-Lesen:** Panel-ID **3a 80 40**, Power-Mode 0x9f (an).
- **Helligkeit** per sysfs (100 → 2047 → 1023): sichtbar dunkel/hell/normal, keine DSI-Fehler – DSI-Befehle laufen über die Bootloader-Strecke, simpledrm zeigt weiter das Bild.
- **Panel wirklich aus** (Testschalter, `~/panelaus.sh`, Akkubetrieb): Panel an (schwarz) **319 mA**, Panel aus (Display-Off, Sleep-In, Reset low, VCI aus) **≈ 240 mA** (ohne Umschaltwert; mit: 247 mA), Power-Mode **0x08 = Sleep**. Wieder an (eigene Init-Folge inkl. DSC/PPS): Power-Mode 0x9d, **Bild fehlerfrei** (Nutzer).
- **Stand:** r14 RAM-gebootet, geflasht ist r12.

## 2026-10-13 13:35–14:30 – Phase 5a, Aufgabe 5: DRM-Gerät gs101-drm (r15–r17, RAM-Boot)
- **r15:** DRM-Gerät (DPP = Primärebene, DECON = CRTC mit Einzelbild-Trigger, DSIM = Encoder + Panel-Bridge + Connector `DSI-1`, Commit-Ablauf mit flip_done, GEM-DMA/CMA). Befund 1: **simpledrm band nach uns** (wartet auf dieselben Regulatoren, aperture erfasst nur gebundene Geräte) → zwei Anzeige-Geräte, phoc Mehr-GPU-Modus, Importe in den DPP scheitern (`swiotlb buffer is full`), **Greeter stürzt in Schleife ab (Error 71)**. Bestätigt per simpledrm-unbind + greetd-Neustart. Befund 2: **Display ließ sich nach Aus nicht wieder einschalten** – `DSI-Senden hängt` ab CASET.
- **Security-Review (Hintergrund, 3 Funde):** Scanout eines freigegebenen Puffers (Adresse > 4 GiB nur im update abgefangen; Wächter schickte Flip-Ereignis bei laufendem Bild; IRQ/Wächter nach unbind). Behoben: `gs101_dpp_check_addr` im atomic_check, Wächter wartet bei laufendem Bild (`gs101_watchdog_action`, bis 1 s), DECON-unbind. KUnit 11 → **13/13**.
- **r16:** simple-framebuffer wird beim Binden endgültig entfernt (`entferne chosen:framebuffer-0`) → nur noch `card1-DSI-1`, Greeter stabil.
- **Ursache Einschalt-Hänger (te-watch.py, DECON HW_TE_CNT + DSIM LINK_STATUS1):** Sobald nach Panel-Reset **TE läuft, sperrt der DSIM Befehle (CMD_LOCK, Bit 25) bis zur ersten Bildübertragung**; danach sind Befehle auch ohne Bilder frei (Helligkeit im Stillstand ok). LP-Befehle umgehen die Sperre nicht.
- **r17** (pmaports `fb277277de`): TE-an als **letzter** Init-Befehl, Diagnose-Lesen davor, Backlight sendet gleichen Wert nicht doppelt, DSI-Zeitlimit 80 ms. **Aus (0x08) → An (0x9d) ohne Fehler, kein Blitz.**
- **Formattest** (`scripts/testbild-fb.py` über /dev/fb0, Phosh gestoppt; viertes Byte 0): Rot/Grün/Blau/Weiß/Schwarz/Grau korrekt → **XRGB8888 = Code 4, ARGB8888 = Code 0** (Bootloader-Belegung; Android-Tabelle 3/7 gilt hier nicht). Damage über fbdev funktioniert (7 Bilder).
- **Ohne Kopie:** DPP liest aus CMA (`RDMA_BASEADDR_Y8 0xf1500000`), Zeilen gepolstert (`SRC_SIZE 0x09600440` = 1088 px). **Stillstand: 0 Bilder in 10 s.** **glmark2-es2-wayland: 668** (simpledrm r12: 488), 0 GPU-Fehler. Farben normal (Nutzer).
- **Stand:** r17 RAM-gebootet, geflasht ist r12. glmark2 nachinstalliert (Alpine 2023.01-r1).

## 2026-10-13 14:30–15:15 – Phase 5a, Aufgabe 6: Abnahme, r18 geflasht
- **Strom (Akkubetrieb, `stromkurz.sh`):** Display aus über Phosh **243 mA** (r12: 321 mA, −78 mA), Panel-Power-Mode 0x08. Display an/Stillstand ≈ **303 mA** (6 Werte, danach schaltete Phosh den Sperrbildschirm ab). Hinweis: r12-Messung „an/Stillstand“ (318 mA) war ungültig – Display ging beim Kabelziehen aus.
- **Zyklen:** r17 18 Zyklen fehlerfrei. **Stresstest** (Helligkeit 2×/s zufällig + Power-Taste): einmal farbige Streifen, Journal 2× `DSI-Senden hängt` direkt nach „an“. Ursache: Helligkeitswechsel hielt `ctx->lock` und wartete auf die DSI-Sperre bis zum ersten Bild, der Commit-Thread brauchte `ctx->lock` (drm_panel_enable → backlight_enable) vor dem Flush → Blockade bis 2×80 ms, Panel zeigte leeren Bildspeicher. **r18:** Backlight nicht mehr an drm_panel gekoppelt → Stresstest 10 Zyklen, 0 Fehler, keine Streifen.
- **30-min-Nutzung** auf Nutzerwunsch verkürzt (CMA frei unverändert 98 MB, 0 Fehlerzeilen, 0 GPU-Fehler).
- **Neustart** aus Display an und Display aus → Fastboot, sauber. **Ausschalten** (Phosh-Menü, ohne Kabel) mit aktivem gs101-drm: bleibt aus. Mit Kabel startet das Pixel nach `poweroff` neu (Bootloader-Ladeverhalten, kein Treiberfehler).
- **Notbremse:** `/etc/modprobe.d/gs101-drm-aus.conf` (blacklist gs101_drm + panel_samsung_s6e3fc3) → Modul nicht geladen, simpledrm `Unknown-1` liefert Phosh. Danach entfernt.
- **Stolperfalle:** geflashter r12 + r18-Module auf dem Rootfs → BTF-Fehler, u. a. `exynos_mailbox` fehlt → keine Regler → weder simpledrm noch GPU → Bild bleibt beim Google-Logo (SSH geht). Gelöst durch Flashen von r18.
- **Freigabe Nutzer […]:** Slot a, `fastboot flash boot_a` (`e112f6e1…`) + `vendor_boot_a` (`1e64aa01…`), `fastboot reboot` → `#19-postmarketOS`, card1 = gs101-drm (`DSI-1`), card2 = panfrost; simpledrm band diesmal zuerst und wurde per aperture verdrängt (beide Startreihenfolgen erprobt). 0 BTF-/Anzeigefehler.
- **Offen/Nacharbeit:** gelegentlich `swiotlb buffer is full` (phoc versucht Client-Puffer direkt zu importieren, DPP lehnt ab, Rückfall aufs Zusammensetzen – harmlos); Initramfs meldet `/dev/fb0 did not appear` (Regler-Module erst im Rootfs). Nächste Phase: 5b (DSIM/D-PHY selbst).

## 2026-10-13 15:20–15:40 – Phase 5a: Abschluss-Review
- **Reviewer (frischer Kontext, opus):** keine kritischen Funde; Commit-/IRQ-/Sperrlogik und simpledrm-Rückfall als schlüssig bewertet. Wichtig: Nachweis Abnahme 6 auf r18 → Journal über alle r18-Boots: **15 Zyklen, 0 Fehler**; Nutzer bestätigt Helligkeit bleibt über Aus/An, Regler-Bereich, Touch.
- **Aufgeschoben (r19 bzw. 5b):** Helligkeit 0 wird im Betrieb als 0 gesendet (Spec: < 4 → 4); `ctx->on` doppelt belegt, `enable` ohne `powered`-Prüfung; Probe-Reihenfolge Regler/Reset-GPIO; `atomic_disable` wartet nicht auf laufendes Bild; keine FIFO-Erholung nach DSI-Timeout; Fremd-dma-buf-Import über DPP (swiotlb-Meldungen); Kleinkram (debugfs devm, Kconfig-Selects, INT_EN defensiv, log_state → dev_dbg). Für 5d: frame_count/debugfs lesen MMIO → bei abschaltbaren Domänen absichern.
- **Offen:** Journal nach einigen Tagen Alltag auf `kein Bildende`, `DSI-Senden hängt`, `DECON-Fehler` und CmaFree prüfen.

## 2026-10-13 16:52 – Phase 5b: SYSREG_DISP-Einzeltest
- **Vorbereitung (Laptop x1):** pmaports-Zweig `local/5b` (32 Patches), Kernel-Baum `linux/` aus Tarball + Patches 0001–0008 (Export identisch, nachdem `core.abbrev=9` gesetzt war – sonst nur kürzere `index`-Hashes). Code wird auf dem Laptop geschrieben, KUnit/Build/Commit laufen per SSH auf dem Baurechner (`user@192.0.2.1`, Schlüssel `~/.ssh/baurechner`). Das Handy hängt am Laptop.
- **Vorhaben:** genau ein 32-Bit-Lesezugriff auf `0x1C221008` (DISP_DPU_MIPI_PHY_CON) mit `devmem2`, r18. Android liest/schreibt das Register aus EL1 (`dsim_reg_init`), wir noch nie. Nachbar CMU_DISP (0x1C200000) hat beim Lesen das Gerät aufgehängt.
- **Bei Hänger:** Power-Taste lang halten (bis zum Neustart), r18 startet aus dem Flash.
- **Ergebnis:** Fall A – `Read at address 0x1C221008: 0x00000001`, kein Hänger. Bit 0 `M_RESETN_M0` = 1 (D-PHY nicht im Reset, Bild läuft), Bit 4 `SEL_RESET_DPHY0` = 0 (Reset kommt aus dem SYSREG). → Task 3 mit SYSREG-Knoten (`samsung,disp-sysreg`).

## 2026-10-13 16:55–17:05 – Phase 5b: Task 2 + 3, r19
- **Task 2 (Kernel-Baum):** `gs101_dsim_seq.{h,c}` (Init/Stopp als Daten) + `gs101_dsim_seq_test.c`. KUnit (Baurechner): vor `gs101_dsim_seq.c` Build-Fehler `No rule … gs101_dsim_seq.o` (erwartet), danach **21/21** (gs101-drm-hw 13, gs101-drm-dsim-seq 8) im ersten Anlauf. W=1 ohne Warnungen.
- **Task 3:** DSIM holt D-PHY, Bias, PMU-Regmap (`samsung,pmu-syscon`), SYSREG_DISP (neuer Knoten `sysreg_disp: syscon@1c221000`, `samsung,disp-sysreg`), TE-pinctrl (`hw_te_on`/`hw_te_off` = `disp_te_pri_on/off`); debugfs `dsim` erweitert, neu `dsim-regs`. Vorab geprüft: PMU 0x3eb8 liegt im schreibbaren Regmap-Bereich (`GS101_PHY_CTRL_USB20`…`UFS`). KUnit 21/21, W=1 + DTB sauber. pmaports `0dc1ac48c3` (Baurechner) / `515f118f23` (Laptop), pkgrel 19, Build ~1 min.
- **Gerät:** r19 per apk installiert (sudo jetzt durch Claude), Images geholt (sha256 gleich), RAM-Boot → `#20-postmarketOS`. Probe: `DSIM0 Version 0x02060000 übernommen (Command-Mode), D-PHY 0x000000001c2e0100, PMU ja, SYSREG ja, TE-pinctrl ja, Init 119/Stopp 22 Schritte`; kein `SMC failed`.
- **Registervergleich** (`dsim-regs`, 581 Zeilen = 69 DSIM + 64 Bias + 448 D-PHY, `docs/phase5/2026-10-13-dsim-regs-r19.txt`): nur Status-Register weichen ab – DSIM `+0x000C` LINK_STATUS1 (Dump 0x04000000, jetzt 0), `+0x0050` INTSRC (0x61000000 → 0x73140000). **Alle Konfigurationsregister = Bootloader-Dump.**
- **Regression (Nutzer):** 3× Power-Taste aus/an, Bild jedes Mal korrekt; `dsim`: übernommen, Inits 0, Stopps 0; 4× `an:`, keine Fehlerzeilen.
- **Stand:** r19 RAM-gebootet, geflasht ist r18 (Rootfs hat r19-Module – normaler Neustart startet r18 mit r19-Modulen, vgl. Stolperfalle 5a).

## 2026-10-13 17:05–17:26 – Phase 5b: Task 4, r20 (eigenes DSIM-Aus/An)
- **Änderung:** Encoder `atomic_enable/disable` im DSIM (Init/Stopp-Abläufe, PMU-Isolation, TE-pinctrl), `gs101_decon_quiesce()`, `transfer()` im Zustand aus → `-ENODEV`, Modulparameter `dsim_keep`; Panel: Reset von `prepare` nach `enable`. KUnit 21/21, W=1 sauber. pmaports `f0b0feec64` (Baurechner), pkgrel 20, Build ~1 min. RAM-Boot → `#21-postmarketOS`.
- **Notschalter zuerst:** `dsim_keep=1`, 2× Aus/An (Nutzer: Bild korrekt) → `übernommen`, Inits 0, Stopps 0. Danach `dsim_keep=0`.
- **Erstes eigenes Aus:** `Stopp (0): PLL_CON0 0x00000202 PLL_STAT0 0x00000000 MC_GNR_CON0 0x00000000` (PLL aus, nicht eingerastet, Lanes aus), Panel Power-Mode 0x08, `Zustand aus`, `dsim-regs` liest die D-PHY nicht (69 Zeilen). DSIM im Aus = Reset-Werte nach SWRST (u. a. CLK_CTRL 0x000200FF, CONFIG 0x04807D00, TIMEOUT 0xFFFFFFFF, CMD_TE_CTRL0/1 0) – `docs/phase5/2026-10-13-dsim-regs-r20-aus.txt`.
- **Erstes eigenes An:** `erste eigene Init: PLL_STAT0 0x00000001 DPHY_STATUS 0x0000010f CLK_CTRL 0x06131f04`, Panel `an: … Power-Mode 0x9d`, Nutzer: Bild korrekt. **Registervergleich nach eigener Init: nur LINK_STATUS1 (+0x0C) und INTSRC (+0x50) weichen ab** – auch die von der CAL nicht geschriebenen Register und der ganze D-PHY-Bereich gleichen dem Bootloader-Dump (`…-dsim-regs-r20-an.txt`).
- **Strom Display aus (Akku, `stromkurz.sh`, 24 Werte):** Mittel **237 mA** (ohne einen Ausreißer 397 mA: ~230 mA) – r18: 243 mA → −6…−13 mA, Kriterium ≤ 243 ✓. Erster Messversuch ungültig (Kabel nach ~50 s wieder gesteckt, vor dem ersten Messwert; Anleitung jetzt mit Dauer statt Uhrzeit). Log `docs/phase5/2026-10-13-strom-r20-aus.log`. Fazit: DSIM/D-PHY-PLL kostet wenig; der Rest der Grundlast liegt bei Takten/Energiedomänen (5d).
- **Stresstest:** Helligkeitsschleife (zufällig 4–2047, 2×/s) + debugfs-Leseschleife (`dsim-regs`, `dsim`) als root-Units, dabei 20× Power-Taste (Nutzer: Bild jedes Mal korrekt) → Inits 26 / Stopps 27 (Display aus), Fehler 0, 22 neue `an:`, **keine Fehlerzeilen**, Leseschleife ohne Hänger.
- **Phosh-Leerlauf** (idle-delay 30 s): Display ging 33 s nach „an“ selbst aus, Power-Taste → Bild korrekt, Inits = Stopps = 28, Helligkeit 1023 erhalten. idle-delay zurück auf 300.
- **Leistung/Stillstand:** glmark2 onscreen **857** (r18: 668), 0 GPU-Fehler. Stillstand 0–2 Bilder je 10 s; Gegenprobe mit `drm.debug=0x10` über 20 s: **2 Bilder = 2 Atomic-Commits** (17:25:36, 17:25:41) → Übertragungen kommen von phoc-Neuzeichnungen (am Kabel, vermutlich Ladeanzeige), nicht vom Treiber.
- **Stand:** r20 RAM-gebootet, geflasht ist r18. sudo auf dem Handy jetzt durch Claude (`sudo -S`).

## 2026-10-13 17:27–17:35 – Phase 5b: Task 5, r21 (Rettung, Panel-Diagnose)
- **Änderung:** DSIM-Rettung nach DSI-Hänger (Work-Item: `drm_atomic_helper_suspend/resume`, Abstand 10 s, höchstens 3 in Folge ohne Bild), debugfs `gs101-drm/recover`, `dsim` zeigt Rettungen; DECON `gs101_decon_frames()`; Panel: debugfs `dri/*/DSI-1/panel/status`, Helligkeit 0 → 4, `enable` prüft `powered`, Reset-GPIO vor den Reglern holen. KUnit 21/21, W=1 sauber. pmaports `b30480e146` (Baurechner), pkgrel 21. RAM-Boot → `#22-postmarketOS`.
- **Panel-Status nach Boot:** `Zustand an` (nicht „übernommen“ wie im Plan erwartet – der Übernahme-Zweig in `enable` läuft schon beim Binden und setzt `adopted` zurück; korrekt), ID 3a 80 40, Power-Mode 0x9f (Übernahme), wie r19-Boot. Status liegt doppelt: `dri/1/…` und `dri/gs101-drm/…`.
- **Helligkeit 0:** `Helligkeit 4 gesendet, 0 eingestellt`; Nutzer: dunkel, aber sichtbar.
- **Aus/An mit Status:** aus → Panel `Zustand aus`, `Power-Mode 0x08 (aus)`; an → korrekt.
- **Rettung bei Display an:** `echo 1 > …/recover` → `Rettung: Anzeige aus und wieder an`, Panel aus/an, `Rettung fertig (0)`; dann 3× im Abstand von 15 s → `Rettungen 4`, Nutzer: Bild jedes Mal korrekt. `in Folge` zählt erzwungene Rettungen mit (kosmetisch; der automatische Pfad setzt den Zähler bei neuen Bildern zurück).
- **Rettung bei Display aus (Review-Fokus 4):** `Rettung fertig (0)`, kein neues `an:`, DSIM bleibt `aus`, Inits unverändert; Nutzer: Display blieb aus.
- **Regression:** 5× Aus/An (Nutzer: korrekt), Inits 14 / Stopps 15, Fehler 0, keine Fehlerzeilen.
- **Stand:** r21 RAM-gebootet, geflasht ist r18.

## 2026-10-13 17:34–17:50 – Phase 5b: Task 6, Abnahme, r21 geflasht
- **Stabilität:** vorher (17:34:47) CMA frei 108592 kB, Fehlerzähler 5 (= die 5 erzwungenen Rettungen). Nutzung laut Journal nur ~50 s (ein Einschalten, Konsole + 2 Apps) statt 15 min – **Ruling Nutzer: verkürzt akzeptiert**. Nachher: Fehlerzähler 5 (unverändert), 0 GPU-Fehler, Inits = Stopps = 15, CMA frei 98388 kB (Apps geöffnet; Abfall über 1 min nicht beurteilbar).
- **Notbremse:** Blacklist → RAM-Boot r21 → `gs101_drm` nicht geladen, `card1-Unknown-1` (simpledrm), phoc läuft. Datei danach entfernt.
- **Neustart/Ausschalten (Review-Fokus 3), abweichend vom Plan:** Rootfs hatte r21-Module bei geflashtem r18 → ein normaler pmOS-Neustart wäre an der Modul-Fehlanpassung gescheitert (5a-Stolperfalle). Geprüft wurde deshalb, ob der **Bootloader** das Display nach unserem Zustand wieder in Gang bringt: (c) Display an → `reboot bootloader` → Fastboot-Bildschirm sichtbar; (a) Display aus (`Stopp (0)`, `Zustand aus`) → `reboot bootloader` → sichtbar; (b) Display aus → Unit wartet auf DSIM `aus`, `poweroff` nach 30 s (Kabel gezogen) → Gerät aus (Journal 17:42:50/17:43:20), Power+Leiser → Fastboot sichtbar. Normaler pmOS-Boot mit Bild nach dem Flashen geprüft (s. u.).
- **Abnahme 0–9:** alle ✅ (6 mit Anmerkung Stillstand = phoc-Commits, 8 mit verkürzter Nutzung) – Tabelle im Chat, Ledger.
- **Befehl (Freigabe „ja, flash r21“):** Slot a, `fastboot flash boot_a` (`3fb2abe8…`) + `vendor_boot_a` (`17e2f31a…`), `fastboot reboot` → `#22-postmarketOS`, `card1-DSI-1`, `übernommen`, keine BTF-/Modulfehler.
- **Nach dem Flashen:** Gerät ging einmal aus und startete neu – Ursache: Ausschalten über das Phosh-Menü (`poweroff requested from client … gnome-session`, 17:47:47; langer Druck auf die Power-Taste), mit Kabel startet das Pixel danach neu. Kein Treiberfehler; damit zugleich zweimal normaler r21-Boot mit Bild. Danach kurzes Aus/An: `Stopp (0)` (PLL aus), `erste eigene Init: PLL_STAT0 0x00000001`, Panel 0x9d, Nutzer: Bild korrekt.
- **Ergebnis:** Phase 5b abgeschlossen, r21 geflasht.

## 2026-10-13 17:55–18:17 – Phase 5b: Abschluss-Review, Fixes, r22 geflasht
- **Review (frischer Kontext, opus, Kernel b9e9917..bdc0c0ac7):** Verdikt „With fixes“. **Critical:** Rettung per `drm_atomic_helper_suspend/resume` – `resume` ruft `drm_mode_config_reset()` ohne Sperren (im Baum nachgeprüft) und ersetzt `crtc/plane->state`, während phoc committen kann → Use-after-free möglich; zwischen suspend und resume sind alle Sperren frei (Shutdown/phoc-Commits). **Important:** `gs101_dsim_run()` brach den Stopp beim ersten Zeitlimit (STOPSTATE) ab → bei hängendem Link blieben PLL/Lanes an, Zustand trotzdem `aus`. Minor: Rettungsbudget ohne „CRTC aktiv“-Prüfung, erzwungene Rettungen zählten mit; Panel-Übernahme-Lesen ohne `ctx->lock`; D-PHY-Lesen hängt am Zustand statt an der Isolation; Lebensdauer `recover`-Datei/Work; KUnit-Modell setzt SWRST auf 0 statt echter Resetwerte.
- **Fixes (r22, pmaports `7855e025f7`):** Rettung unter einem Sperrsatz (`DRM_MODESET_LOCK_ALL_BEGIN` → `duplicate_state` → `disable_all` → `commit_duplicated_state`, kein Reset), Prüfung „Herunterfahren / CRTC aktiv“ unter den Sperren, bei nichts zu tun Budget zurück; erzwungene Rettungen verbrauchen kein Budget; Stopp läuft „best effort“ weiter und liefert den ersten Fehler (Init bricht weiter ab); Übernahme-Lesen im Panel-Probe unter `ctx->lock`. KUnit 21/21, W=1 sauber (zuerst fehlte `drm/drm_drv.h` für das Sperr-Makro).
- **Gerät r22 (RAM):** 3× `recover` **während glmark2 im Vollbild** (phoc committet dauernd) → 3× `Rettung fertig (0)`, kein WARNING/Oops, glmark2 lief durch, phoc lebt, Nutzer: Bild jedes Mal korrekt, `in Folge 0`. Display aus + `recover` → `Rettung übersprungen: Anzeige aus …`, kein Panel-an. 5× Aus/An (Nutzer: korrekt), Inits = Stopps = 10, 0 Fehler, 0 GPU-Fehler.
- **Befehl (Freigabe „ja, flash r22“):** Slot a, `fastboot flash boot_a` (`72306da2…`) + `vendor_boot_a` (`3b04698a…`), `fastboot reboot` → `#23-postmarketOS`, `card0-DSI-1`, `übernommen`, keine BTF-/Modulfehler.
- **Aufgeschoben (Minor):** D-PHY-Lesepfade an tatsächliche Isolation koppeln (`phy_power` mit Rückgabewert), devm-Lebensdauer `recover`/Work, KUnit-Modell mit gemessenen Resetwerten + Fall „STOPSTATE bleibt 0“.

## 2026-10-13 18:36 – Phase 5c: Reset-Messung (vor der Spec)
- **Vorhaben:** `scripts/reset-probe.sh` (als root per `sudo sh ~/reset-probe.sh ~/reset-probe`), r22, nur bei Display aus (DSIM `aus`). Schritte: (0) **einmal `CLOCK_CON` 0x1C305000 lesen** (DECON main +0x5000, nie gelesen, die CAL schreibt es); (1) DECON0 per-frame aus wie CAL `decon_reg_stop_perframe_dsi` (sonst sofort aus); (2) DECON-Reset `GLOBAL_CON.SRESET`; (3) DSC0/1-Reset `DSC_CONTROL_1` Bit 28 setzen und wieder lösen; (4) `IDMA_SRESET` + `DPP_SRESET` L0. Vor/nach jedem Schritt Dump (DECON0, DECON_WIN, DECON0_WINCON, DECON_SUB, DPU_DMA_L0, DPP_L0) mit `dpu-regdump.py` (auf dem Handy die Repo-Fassung, ohne CMU_DISP). Danach Neustart (r22 geflasht).
- **Zweck:** Reset-Werte und Reichweite der Resets für die 5c-Spec (welche Register die eigene Init schreiben muss; TE-Polarität in `TRIG_CON`; TZPC-Register wie `RDMA_MST_SECURITY`).
- **Bei Hänger:** Power-Taste lang halten; letzte Logzeile in `~/reset-probe.log` zeigt den Schritt.
- **Ergebnis (18:37, kein Hänger):** `CLOCK_CON` 0x1C305000 lesbar, Wert **0** (auch nach DECON-Reset). DECON stoppt sofort per-frame (`GLOBAL_CON` 0x133 → 0x122, RUN_STATUS 0 ohne Warten). Dumps unter `docs/phase5/2026-10-13-reset-probe/`.
  - **DECON-Reset** (`GLOBAL_CON` → 0x20) löscht DECON main (INT_EN, INT_EN_EXTRA, DATA_PATH, SRAM_EN, BLD_BG, OF_SIZE_0–2, OF_TH_TYPE, Schatten, FRAME_COUNT) und **WINCON5** (→ 0). **Nicht** betroffen: `TRIG_CON` (0x3070 bleibt, TE-Polarität also kein Reset-Opfer), TRIG_CON_SECURE, INT_TIMEOUT_VAL, OF_WM_CON, WAIT_CYCLE, alle DECON_WIN-Register, ganz DECON_SUB (DSC, DSIMIF).
  - **DSC-Reset** (`DSC_CONTROL_1` Bit 28) wirkt sofort und löscht sich selbst (Lesewert 0x20). Reset-Werte: CONTROL_0 **0** (Bootloader 0xE → nur Bootloader), CONTROL_1 0x20, CONTROL_3 0, PPS04–35 und PPS76–87 Standardwerte; **PPS36–75, PPS00_03, CRC_0, TZ_CONTROL bleiben** (= Reset-Werte bzw. TZ).
  - **IDMA/DPP-Reset** löschen sich selbst. Reset-Werte: RDMA_IRQ 0xFF6, IN_CTRL_0 0x00400000, SRC/IMG_SIZE 0, BASEADDR 0, RECOVERY/DEADLOCK_CTRL 0xFFFFFFFE, DPP IRQ_MASK 3, LC_CON 0, IO_CON 0, IMG_SIZE 0. **Bleiben:** RDMA_ENABLE (MO 0x40), QoS-LUTs, BUS_CTRL, DYNAMIC_GATING, **MST/SLV_SECURITY 1**, DPP_COM_TZPC 1.
- **Neustart** aus diesem Zustand (DECON/DSC/DPP zurückgesetzt): Bootloader bringt das Bild, r22 bootet normal (`#23`), DSIM `übernommen`, Bildzähler läuft.

## 2026-10-13 19:20–19:38 – Phase 5c: Task 1, r23 (gemeinsamer Ausführer, 5b-Reste)
- **Änderung:** `gs101_seq.{h,c}` (Ablauf-Ausführer für DSIM/DECON/DPP, aus `gs101_dsim.c` herausgelöst), KUnit `gs101_seq_test.c` (u. a. „STOPSTATE bleibt 0“), DSIM-Modell mit gemessenen Reset-Werten; `gs101_dsim.c`: D-PHY-Lesen hängt an `phy_isolated` (Ergebnis des PMU-Schreibens), `recover` erst nach Host-Anmeldung, devm-Aufräumen. Code aus dem Spike-Patch. KUnit rot (`gs101_seq.h` fehlt) → **26/26**, W=1 sauber. Kernel `108b7eb31` (Baurechner) / `5be2d9b19` (Laptop), Inhalt gleich; pmaports `d633558cb0` / `e94ea401dc`, pkgrel 23, Bau ~70 s.
- **Gerät:** r23 per apk, Images geholt (sha256 gleich), RAM-Boot → `#24-postmarketOS`. Probe wie r22 (DSIM/DECON/DPP übernommen, Init 119/Stopp 22). Display aus → `Stopp (0): PLL_CON0 0x00000202 PLL_STAT0 0 MC_GNR_CON0 0`, debugfs `dsim`: `D-PHY isoliert, nicht gelesen`, `dsim-regs` endet mit `# D-PHY isoliert: nicht gelesen`. An → `erste eigene Init: PLL_STAT0 0x00000001`, Panel `an: ID 3a 80 40`, PLL_CON0 0x1202. `recover` → `Rettung fertig (0)`. Danach 2 weitere Aus/An (Plan: 3): Inits = Stopps = 4, keine Fehlerzeilen. Nutzer: Bild normal.
- **Stand:** r23 RAM-gebootet, geflasht ist r22 (Rootfs hat r23-Module).

## 2026-10-13 19:38–20:10 – Phase 5c: Task 3, r24 (DECON/DSC/DPP selbst zurückgesetzt und initialisiert)
- **Änderung:** `gs101_decon.c`/`gs101_dpp.c` aus dem Spike-Patch (Inhalt gegen den Patch geprüft: gleich). KUnit 35/35, W=1 sauber. Kernel `6eda04ea1` (Baurechner) / `59bbd38f3` (Laptop), pmaports `f085f0c4a7` / `b50ca50909`, pkgrel 24, Bau ~65 s. RAM-Boot → `#25-postmarketOS`; Probe `DECON0 … übernommen …, Abläufe Init 68/Stopp 11/Reset 8 Schritte`.
- **Notschalter zuerst (`decon_keep=1`):** `decon-regs`/`dpp-regs` gegen den Bootloader-Dump: nur erlaubte Abweichungen (FRAME_COUNT, GLOBAL_CON IDLE, TRIG_CON 0x3070, HW_TE_CNT, INT_EN 0x3011, OF_LEVEL, RDMA_ENABLE OP_STATUS, XRGB-Format 0xFF400400, SRC_SIZE 0x09600440, BASEADDR CMA, DMA-Debug, DPP_IO_CON 0, Schatten) – `docs/phase5/2026-10-13-decon-dpp-regs-r24-uebernommen.txt`. 2× Aus/An: DECON/DPP bleiben `übernommen` (Inits/Stopps 0), DSIM eigene Init, 0 `DECON-Fehler` (EXTRA-IRQ ruhig), Bild normal (Nutzer).
- **Erstes eigenes Aus (`decon_keep=0`):** `Stopp (0): Zustand aus, GLOBAL_CON 0x00000020 TRIG_CON 0x00003070 DATA_PATH 0x00000000 WINCON5 0x00000000 DSC0 CONTROL_1 0x00000020`, DPP `Stopp (0): RDMA_IN_CTRL_0 0x00400000 BASEADDR_Y8 0x00000000 DPP_IO_CON 0x00000000`. Register im Zustand aus = Reset-Messung D bis auf HW_TE_CNT und ein DMA-Debugregister (`…-regs-r24-aus.txt`).
- **Erstes eigenes An:** `eigene Init (0): Zustand an, GLOBAL_CON 0x00000120 … DATA_PATH 0x000000b1 WINCON5 0x00000001 DSC0 CONTROL_1 0x00000222`, Panel `an: ID 3a 80 40`. **Bild normal** (Nutzer). Register nach eigener Init = dieselben erlaubten Abweichungen wie im übernommenen Zustand (`…-regs-r24-an.txt`), FRAME_COUNT beginnt bei 0.
- **Strom Display aus** (Akku, 24 Werte): Mittel **233 mA**, Median 229 mA, ohne Ausreißer 317 mA: 229 mA (r20/r21: 237 bzw. ~230) → praktisch gleich; Kriterium ≤ 237 ✓ (`docs/phase5/2026-10-13-strom-r24-aus.log`).
- **Leistung:** Stillstand 0 Bilder/10 s, **glmark2 853**, 0 GPU-Fehler.
- **Belastung:** Helligkeitsschleife (zufällig, 2×/s) + Leseschleife (`decon-regs`, `dpp-regs`, `dsim`) als root-Units, dabei ~28 Aus/An (Nutzer: Bild jedes Mal normal): Units `success`, DECON Inits = Stopps = 32, Resets 32, sofort 0, Starts ohne RUN 0; DPP 32/32; DSIM 35/35; 0 Fehlerzeilen, 0 `DECON-Fehler`.
- **Phosh-Leerlauf** (idle-delay 30 s): Display ging selbst aus, Stopp mit Reset. **Notschalter bei zurückgesetztem DECON:** `decon_keep=1` im Zustand aus → An führt die Init trotzdem aus (Inits +1), 2 weitere Aus/An ohne Reset (Stopps blieb 33), Bild normal; zurück auf `decon_keep=0`, idle-delay 300; weitere Zyklen mit Reset (Stopps 40, Inits 39, Fehler 0).
- **Stand:** r24 RAM-gebootet, geflasht ist r22 (Rootfs hat r24-Module).

## 2026-10-13 20:13–20:32 – Phase 5c: Task 4, Abnahme, r24 geflasht
- **Rettung (r24, RAM):** bei Display an `Rettung fertig (0)`, DECON Stopps/Inits/Resets je +1 (voller Reset). **3× während glmark2** (offene SSH-Sitzung): 3× `fertig (0)`, glmark2 lief durch (**Score 851**), phoc lebt, 0 Fehler. Erster Versuch mit `nohup glmark2 … &` ergab Score 0 – Gegenprobe ohne Rettung mit derselben Startart ebenfalls FPS 0 → Artefakt der Startart. Bei Display aus: `Rettung übersprungen`, bleibt aus.
- **Stabilität:** CMA frei 116276 → 108580 kB (Apps), 0 Fehlerzeilen, 0 GPU-Fehler; Nutzung laut Journal nur ~1 min – **Ruling Nutzer: verkürzt akzeptiert**.
- **Neustart/Ausschalten:** (a) Display aus (DECON zurückgesetzt) → `reboot bootloader` → Fastboot-Bild sichtbar; (b) Display aus → `poweroff` nach 30 s, Kabel gezogen → aus, Power+Leiser → Fastboot sichtbar; (c) Display an → `reboot bootloader` → sichtbar.
- **Notbremse:** Blacklist → RAM-Boot r24 → `gs101_drm` nicht geladen, `card1-Unknown-1` (simpledrm), phoc läuft. Datei entfernt.
- **Abnahme 0–10:** alle ✅ (8 mit verkürzter Nutzung, 10 Code-Teil im Abschluss-Review).
- **Befehl (Freigabe „ja, flash r24“):** Slot a, `fastboot flash boot_a` (`5cee222b…`) + `vendor_boot_a` (`ee6c31f1…`), `fastboot reboot` → `#25-postmarketOS`, `card1-DSI-1`, DECON/DPP `übernommen`, keine BTF-/Modulfehler.
- **Nach dem Flashen:** Aus (20:33:16, `Stopp (0)` mit Reset) → An (20:36:44, `eigene Init (0)`, Panel `an`), Inits = Stopps = 1, 0 Fehler; Nutzer: Bild normal.

## 2026-10-13 20:35–21:10 – Phase 5c: Abschluss-Review, Fixes, r25 geflasht
- **Review (frischer Kontext, opus, Kernel b564dca3b..59bbd38f3):** Verdikt „With fixes“. **Important I1:** Nach gescheitertem DECON-Stopp (RUN_STATUS bleibt 1, z. B. hängender Link bei einer Rettung) wurde der DPP trotzdem zurückgesetzt – Reset bei womöglich offenem DMA-Lesezugriff; beim nächsten An Reset ohne erneuten Stopp. Minor: Start/IRQs im Zustand fehler, DPP „an“ vor Commit-Werten, isolierte D-PHY im DSIM-Stopp angefasst, kein synchronize_irq, gemeinsames Ratelimit, EXTRA-IRQ ungezählt, KUnit-Lücken, Ledger-Formulierung.
- **Fixes (r25):** reine Entscheidungs-Helfer `gs101_decon_may_start/may_reset_dpp/enable_act` (KUnit), kein DPP-Reset bei `aus-ohne-reset`, beim An erst „Stopp sofort“, nur bei Erfolg Reset + Init; Start nur übernommen/an + DPP bereit; DPP „an“ erst nach Commit; DSIM-Stopp überspringt isolierte D-PHY; synchronize_irq; Ratelimit je Block; debugfs `EXTRA-IRQs`. KUnit rot → **37/37**, W=1 sauber. Kernel `ef8ae32c3` / `5772c4d39`, pmaports `856867dffb` / `54728da62f`, pkgrel 25.
- **USB-Aussetzer:** Kopie des Pakets aufs Handy hing (Laptop: `cdc_ncm … transmit queue 0 timed out` ab 20:54:04, bekannt seit Phase 4); Kabel neu gesteckt, dann `scp -l 48000` (gedrosselt) → ok. Handy lief durch (Laufzeit 31 min).
- **Gerät r25 (RAM, `#26`):** 8 Aus/An mit Reset, Bild normal (Nutzer); 3× `recover` während glmark2 → `fertig (0)`, glmark2 **838**, phoc lebt; Inits = Stopps = 11, Starts ohne RUN 0, EXTRA-IRQs 0, 0 Fehler.
- **Befehl (Freigabe „ja, flash r25“):** Slot a, `fastboot flash boot_a` (`93972354…`) + `vendor_boot_a` (`ea96b121…`), `fastboot reboot` → `#26-postmarketOS`, `card1-DSI-1`, keine Modulfehler.

## 2026-10-13 21:10–21:30 – Phase 5d: Recherche und Domänen-Bestandsaufnahme (nur lesend)
- **Recherche:** Android-Quellen (`kernel/google-modules/soc/gs`, `kernel/devices/google/gs101`, Zweig `android-gs-raviole-6.1-android16`) flach nach `quellen/` geklont (gitignored). Domäne aus/an unter Android: Register sichern → SMC `0x82000410` (TZPC sichern, DTZPC + 0x204) → `CONFIGURATION` 0 → `STATUS` 0; an umgekehrt. Linaro-Serie „pmdomain: samsung: add support for Google GS101“ v8 (2026-03-18, nicht gemergt) macht dasselbe, per Patchwork-mbox geholt (`quellen/gs101-pd-v8/`); Patches 5–10 passen in Reihe sauber auf unseren Baum.
- **Befund S2MPU:** Laut Google-Hypervisor-Code starten die S2MPUs nach dem Einschalten im Zustand „alles blockieren“; unter Android stellt pKVM sie wieder her – wir haben kein pKVM. Wichtig für DPU/DISP-Aus (5d.2).
- **Befund CMU_DISP:** vorhandene Register laut `cmucal-sfr.c` nur 0x600/0x604/0x800/0x1800/0x2000–0x2024/0x3004–0x3018; der Hänger in 5a kam vermutlich von nicht vorhandenen Adressen (0x2028–0x20FC u. a.).
- **Gerät (r25, `#26`, Display an):** PMU-Domänenregister per SMC über regmap-debugfs gelesen (`dd bs=15 skip=212 count=434` aus `…-pmu_regs/registers`), kein Schreibzugriff. **Alle Domänen an**, auch die 13 ohne Linux-Nutzer (Kamera ×9, TPU, G2D, MFC, BO). Dump `docs/phase5/2026-10-13-pmu-domaenen-r25.txt`.
- **Entscheidung Nutzer:** 5d zweistufig – 5d.1 ungenutzte Domänen abschalten (Linaro-Treiber), 5d.2 DPU/DISP bei Display aus. Spec `docs/superpowers/specs/2026-10-13-pixel6-phase5d-energiedomaenen-design.md`.

## 2026-10-13 21:30–21:50 – Phase 5d.1: ungenutzte Energiedomänen aus, r26 (RAM-Boot)
- **Ausgangsmessung r25** (Display aus, Akku, neuer Logger `~/stromlog5d.sh` mit `dpms`-Spalte, 10 min, 5-s-Takt): erster Versuch ungültig – beim Kabelziehen schaltete Phosh das Display ein (`dpms On`, 300–700 mA). Zweiter Versuch (erst Kabel ziehen, dann Power-Taste): **40 Werte, Mittel 235 mA, Median 235 mA** (`docs/phase5/2026-10-13-strom-r25-aus.log`).
- **Kernel:** Linaro-Serie v8, Patches 5–10 unverändert per `git am` (6 Commits, Autor André Draszik), W=1 sauber. DT `gs101.dtsi`: PMU-Knoten mit `ranges`, 13 Domänen `google,gs101-pd` (G2D, MFC, CSIS, PDP, DNS→ITP, G3AA, IPP→PDP, ITP, MCSC, GDC, TNR, BO, TPU) mit `samsung,dtzpc`, 13 DTZPC-Adressknoten; dtb W=1 ohne Warnung. Kernel Laptop `88ba54b28` / Baurechner `3c9e7d454` (GL `903e809f…`). Neuer Patch `0009-pmdomain-gs101.patch`, 0008 erweitert; pmaports `25f36b0eb5` (Baurechner) / `f8a5bd645c` (Laptop), pkgrel 26, Bau ~80 s.
- **Gerät:** r26 per apk, Images geholt (sha256 gleich), RAM-Boot → `#27-postmarketOS`. Probe ohne Fehler, „has as child subdomain“ für IPP (unter PDP) und DNS (unter ITP), „PM: genpd: Disabling unused power domains“. `pm_genpd_summary`: **13× off-0**. PMU per SMC gegengelesen: die 13 Domänen `CONFIGURATION 0 / STATUS 0 / STATES 0x80`, alle übrigen weiter `1/1/0x10` (`docs/phase5/2026-10-13-pmu-domaenen-r26.txt`). Kein `-ENOENT`, EL3 nimmt den TZPC-SMC für alle 13 an.
- **Rückschritte:** keine neuen Kernel-Fehlermeldungen gegenüber dem r25-Boot; Bild normal (Nutzer); 5× Aus/An: DECON Inits = Stopps = 5, Fehler 0; Stillstand 1 Bild/10 s; **glmark2 1163** (r25: 838–857; Ursache des Anstiegs offen), 0 GPU-Fehler.
- **Strom r26, Display aus** (gleiche Methode): **33 Werte, Mittel 201 mA, Median 199 mA** (183–218) → **−34 mA (−14 %)** gegenüber r25 (`docs/phase5/2026-10-13-strom-r26-aus.log`).
- **Stand:** r26 RAM-gebootet, geflasht ist r25 (Rootfs hat r26-Module).

## 2026-10-13 21:50–21:55 – Phase 5d.1: Neustart/Ausschalten mit r26
- **(a) `reboot bootloader`** aus r26 (13 Domänen aus) → Fastboot-Bild sichtbar (Nutzer), Slot a.
- **(b) `poweroff`** aus r26 (RAM, `#27`) → Handy aus (Nutzer, Kabel gezogen), Power+Leiser → Fastboot-Bild sichtbar.
- **(c) `reboot`** aus r26 → geflashter r25 (`#26`) startet, SSH da. PMU unter r25 gelesen: alle Domänen wieder **an** (Bootloader/Reset stellt sie her) – saubere Übergabe.
- Danach wieder RAM-Boot r26 (`#27`, 21:54) für die Nutzungsphase.
- **Nutzung (21:54–21:57, r26):** Nutzer […]; laut Uhren nur ~2,5 min statt 30 → **Ruling Nutzer: verkürzt akzeptiert**. Journal: keine Fehlerzeilen, 0 GPU-Fehler, 13 Domänen aus, CmaFree 98380 kB; nur bekannte `plymouthd`-SEGV (auch unter r25).

## 2026-10-13 22:00–22:10 – Phase 5d.1: Abschluss-Review, r26 geflasht
- **Review (frischer Kontext):** „With fixes“, nur Doku. Linaro-Commits = Originalpatches, 0009 = Baum-Diff, DT-Werte = Android/Mainline, sha512 ok, Messung nachgerechnet. **I1:** `pd_ignore_unused` wirkt in 7.3 nicht (genpd schaltet in `of_genpd_sync_state()` direkt ab) – in `core.c` nachgeprüft, Spec/Plan korrigiert; Notschalter ist `status = "disabled"` im DT. Minor-Punkte in Spec/Ledger.
- **Befehl (Freigabe „ja, flash r26“):** Slot a, `fastboot flash boot_a` (`fa2337e1…`) + `vendor_boot_a` (`51a53acd…`), `fastboot reboot` → `#27-postmarketOS`, `card1-DSI-1`, 13 Domänen `off-0`, 0 Fehlerzeilen, keine Modulfehler.
- **Kurz-Check:** Touch (PIN-Eingabe) ok, Akku 96 %, Lader `Charging` → `Full`. glmark2 erst „Could not initialize canvas“ (Phosh-Sitzung noch nicht gestartet), dann **858** (wie r25) → die 1163 aus dem RAM-Test waren ein nicht wiederholbarer Ausreißer. 0 GPU-Fehler.
- **Stand:** r26 geflasht. 5d.1 abgeschlossen, nächste Phase 5d.2.

## 2026-10-13 22:15 – Phase 5d.2: Vorab-Lesetests CMU_DISP / S2MPU DPU0 (angekündigt)
- **Vorhaben:** `scripts/reg-probe.py` (nur 32-Bit-Lesezugriffe über `/dev/mem`, je Register Logzeile + `fsync` vor und nach dem Zugriff), r26, Display an. Reihenfolge: (1) **CMU_DISP** nur die laut `cmucal-sfr.c` vorhandenen Register (0x800 zuerst, dann 0x600/0x604, 0x1800, 0x2000–0x2024, QCH 0x3004–0x3018, Debug 0x7004–0x7018); (2) SYSREG_DISP 0x104/0x108; (3) **S2MPU DPU0** (0x1C160000) Steuer-/Statusregister, danach L1-Einträge VID 0–7 × GB 0–7.
- **Risiko:** Hänger wie 2026-10-13 12:00 (CMU_DISP) bzw. 11:55 (SysMMU) → Power-Taste lang (Hard-Reset), r26 ist geflasht. Die letzte `LESE`-Zeile in `~/reg-probe.log` nennt dann das Register.
- **Ergebnis (1) CMU_DISP (22:10, r26, Display an):** alle 26 vorhandenen Register lesbar, **kein Hänger** → der 5a-Hänger kam von nicht vorhandenen Adressen. Werte: `CONTROLLER_OPTION` 0xF1000000 (Auto-Gating + Energieverwaltung an), `PLL_CON0_MUX_CLKCMU_DISP_BUS_USER` **0x10** (Bus-Takt statt Oszillator), CON1 0, `DIV_CLK_DISP_BUSP` 1, Gates 0x2000–0x2024 je 0x00200000, QCH 0x3004–0x3018 je 0x003F0002, Debug 0x7004–0x7018 5/4/4/4/0/4. **(2) SYSREG_DISP:** DRCG_EN 0, MEMCLK 1.
- **Ergebnis (3) S2MPU DPU0:** `VERSION` 0x11000001 (v1.1), **`CTRL0` 0 = abgeschaltet (lässt alles durch)**, CTRL1 3, CFG 0, INFO 0x800, STATUS 0. Danach **Hänger beim Lesen von `NUM_CONTEXT` (0x100)** – Register gibt es nur in S2MPU v2 → Hard-Reset durch Nutzer (22:13), r26 bootet normal. Skript auf die bestätigten v1-Register beschränkt; **DPU1/DPU2** (22:15): identisch (v1.1, CTRL0 0, CTRL1 3, CFG 0, INFO 0x800, STATUS 0).
- **Folgerung:** Der Bootloader übergibt die drei S2MPUs abgeschaltet. Nach einem DPU-Aus/An starten sie laut Google-Code blockierend → der Treiber muss `CTRL0` = 0 zurückschreiben (Vorab-Test 3 prüft das). Logs: `docs/phase5/2026-10-13-vorab-5d2/`.

## 2026-10-13 22:20 – Phase 5d.2: Vorab-Test 3 – DPU/DISP von Hand aus/an (angekündigt)
- **Messhilfe r27** (nur RAM-Boot, wird nicht geflasht): debugfs `gs101-drm/pd-test` (`gs101_pdtest.c`). Nur bei Display aus (CRTC inaktiv unter allen Modeset-Sperren, DSIM `aus` unter `cmd_lock`): Register sichern (Android `dpu_save`/`disp_save` + S2MPU CTRL1/CFG/CTRL0) → TZPC-SMC sichern + `CONFIGURATION` 0 für DPU, dann DISP → 100 ms → DISP an + SMC wiederherstellen, Liste lesen (Reset-Werte) und zurückschreiben → dasselbe für DPU → alles noch einmal lesen. Kernel `876f96cbb` (Laptop) / `6b2ca30d7` (Baurechner), GL `3cbb24a3…`, W=1 sauber, KUnit 37/37; pmaports `148417587f`, pkgrel 27.
- **Danach:** `decon-regs`, `dpp-regs`, `dsim-regs` lesen (was das Domänen-Aus löscht, über die Soft-Resets aus 5c hinaus), dann Display an: Kommt das Bild mit eigener Init (5b/5c) + CMU/S2MPU-Wiederherstellung?
- **Risiko:** Hänger (SError) beim Zugriff nach dem An, falls EL3 die Zugriffsrechte nicht herstellt → Hard-Reset, geflasht ist r26 (Rootfs dann mit r27-Modulen → erneut RAM-Boot oder r26-Paket zurück).
- **Ergebnis Vorab-Test 3 (22:23, r27, `#28`):** `pd-test` ohne Hänger: PMU vorher 1/1/0x10 → aus **0/0/0x80** (beide) → nachher 1/1/0x10; alle 4 TZPC-SMCs 0; DPU aus 146 µs, DISP aus 242 µs, DISP an 169 µs, DPU an 269 µs. **Verloren:** CMU_DISP 0x1800 (1→0), 0x600 (0x10→0), 0x800 (0xF1000000→0); CMU_DPU dieselben drei; SYSREG_DPU DRCG_EN (0x8003FFFF→0). **Unverändert:** alle QCH (0x003F0002), SYSREG_DISP, DMA-Gating, **S2MPU DPU0–2 CTRL0 = 0** (blockiert nach dem An nicht). Zurückgeschrieben → gleich vorher. DECON/DPP/DSIM gegen den 5c-Zustand „aus“: nur Zähler/Debug, WIN5 FUNC_CON_0/END_POSITION, DSIMIF0_SEL (0→4), DSIM +0x20/+0x50 – alle 5c-Kandidaten (Spec 5c 3.4) unverändert. **Display an danach: eigene Init (0), DSIM-PLL eingerastet, Panel an, Bild normal (Nutzer).** Dumps `docs/phase5/2026-10-13-vorab-5d2/`.
- **Folgerung (Spec 5d.2):** nur CMU_DPU (+SYSREG_DPU) und CMU_DISP sind wiederherzustellen; EL3 stellt die Zugriffsrechte her, S2MPU kein Hindernis.

## 2026-10-13 22:40 – Phase 5d.2: r28 (Domänen DPU/DISP bei Display aus)
- **Änderung:** DT `pd_dpu` (Kind von `pd_disp`) + DTZPC, `power-domains = <&pd_dpu>` an decon0/dpp0/dsim0/cmu_dpu, `sysreg_dpu` ohne `clocks`, decon0 + Bereiche `cmu-disp`/`sysreg-disp`; `clk-gs101.c`: CMU_DPU mit Runtime-PM (`exynos_arm64_register_cmu_pm`); gs101-drm: Runtime-PM je Gerät (`gs101_pd_*`, Notschalter `pd_keep`), Takte nur bei Display an, CMU_DISP-Rückschreiben im genpd-`PRE_ON` von `pd_dpu`, IRQs aus bei abgegebener Domäne, `frame_count`/debugfs nur bei aktiver Domäne; `pd-test` entfernt. W=1 sauber, dtb 0 Warnungen, KUnit **39/39** (Gegenprobe: ohne MEMCLK-Schreiben scheitert genau der Vergiftungslauf). Kernel `75c813ae6` / `74a67f9a3`, GL `d28908da…`; neuer Patch `0010-clk-gs101-cmu-dpu-pm.patch`; pmaports `6615ff714f`, pkgrel 28.
- **Gerät r28 (RAM, `#29`):** Boot: Bild normal (Nutzer), `disp` hat Unterdomäne `dpu`, beide `on`, Geräte cmu_dpu/dpp/decon/dsi `active`, DECON/DPP/DSIM `übernommen`. „Unable to get CMU sysreg“ für cmu_top gab es schon vorher.
- **Display aus:** `dpu`/`disp` **off-0**, alle vier Geräte `suspended`, PMU 2200/2280 = 0/0/0x80. `frame_count` = 0, alle debugfs-Dateien „# Domäne aus: nicht gelesen“, **`clk_summary` ohne Hänger** (Takt-Kern schaltet die Domäne kurz an; danach wieder off). Display an → Bild normal (Nutzer), Init 0 Fehler, CMU_DISP zurückgeschrieben (`BUS_USER 0x10 OPTION 0xf1000000`).
- **Belastung:** Helligkeitsschleife (2×/s) + Leseschleife (decon/dpp/dsim inkl. -regs, frame_count, pm_genpd_summary) als root-Units, dabei 17 Aus/An (Nutzer: Bild immer normal): Units `success`, DECON Inits 18 / Stopps 19, Domäne an 18 / aus 19, 0 Fehlerzeilen.
- **Strom Display aus (r28):** 78 Werte, Mittel 194,4 mA, Median 188,8 mA (ohne 2 Ausreißer > 300 mA: 190,6). **Aber:** die ersten 33 Werte (Zeitfenster wie r26) 200,9 mA = r26 (200,6) → der Gewinn durch DPU/DISP aus liegt **im Messrauschen**; der Abfall danach kommt mit der Zeit (System kommt zur Ruhe). Log `docs/phase5/2026-10-13-strom-r28-aus.log`.
- **`pd_keep=1`** → Display aus: beide Domänen bleiben `on`, alle Geräte „gehalten“, DECON trotzdem gestoppt + zurückgesetzt; zurück auf 0 → nächstes Aus wieder `off-0`.
- **glmark2:** erster Lauf bei *ausgeschaltetem* Display (Nutzer hatte es aus) → 1202 – ungültig, ohne sichtbare Ausgabe drosselt phoc nicht (erklärt wohl auch die 1163 aus 5d.1). Gültig bei Display an: **1088**, dabei 3× `recover` → `Rettung fertig (0)`, 0 GPU-Fehler, phoc lebt. `swiotlb buffer is full` (DPP, 2 MB) beim glmark2-Start gab es schon unter r26 (bis 38 je Boot) – phoc-Direkt-Scanout-Versuch, kein Rückschritt.
- **Korrektur:** echter Median r28 = 189,2 mA (78 Werte; vorher mit `a[n/2]` 188,8), r26 198,8, r25 235,2.
- **Neustart/Ausschalten aus Display aus (Domänen aus, r28):** (a) `reboot bootloader` → Fastboot-Bild sichtbar; (b) `poweroff` → aus, Power+Leiser → Fastboot sichtbar; (c) `reboot` → Logo kam, geflashter r26 (`#27`) mit r28-Modulen → simpledrm (`card1-Unknown-1`), Bild da. **Phosh-Leerlauf** (idle-delay 30 s): Display ging nach ~50 s aus, `dpu`/`disp` off; zurück auf 300.

## 2026-10-13 23:15–23:35 – Phase 5d.2: Abschluss-Review, r29
- **Review (frischer Kontext):** „With fixes“. **I1:** Scheitert das Domänen-An, greifen beim nächsten Display-aus `quiesce`, CRTC-Abschalten und DSIM-Stopp ungeschützt auf Register zu → SError. **M1:** `gs101_pd_init` ohne devm-Rückgabe. M2–M7: Doku (Lesewege außerhalb gs101-drm, System-Sleep-Ops, Restore-Reihenfolge, DT-Bindung, Helfer-Namen, ungeprüfte CMU_DISP-Gates).
- **Fixes r29:** `pd.held`-Prüfung in quiesce/atomic_disable/DSIM-Stopp; devm-Aktion in `gs101_pd_init`. KUnit 39/39, W=1 sauber. (Zwischendurch scheinbar rot: veraltetes Objekt aus der Gegenprobe, `rsync -a` übernahm die ältere mtime → `touch` + Neubau.) Kernel `2719d9f59` / `863bdadd3`, GL `9fbaf3d2…`; pmaports `d4a3d53ef1` / `483838a6ae`, pkgrel 29. Spec 5d.2 Abschnitt 6, CLAUDE.md (Warnhinweise Display aus) ergänzt.
- **Stand:** r28 RAM-gebootet (Nutzungsphase ab 23:15), r29 gebaut, geflasht ist r26.

## 2026-10-14 07:40–08:05 – Phase 5d.2: Nutzung, r29 RAM-Test, r29 geflasht
- **r28 über Nacht:** lief 8½ h (23:13–07:42, `#29`), Display meist aus (Domänen aus), 2× an; 0 Fehlerzeilen, 0 GPU-Fehler, CmaFree 108592 kB. Nutzer: […].
- **r29 (RAM, `#30`):** Bild beim Start normal, 3× Aus/An (Nutzer: Bild normal) → DECON Inits 4 / Stopps 5, Domäne an 4 / aus 5, CMU_DISP 4× zurückgeschrieben, 0 Fehler, `dpu`/`disp` off bei Display aus.
- **Befehl (Freigabe „ja, flash r29“):** Slot a, `fastboot flash boot_a` (`8a5ccd7a…`) + `vendor_boot_a` (`000b357d…`), `fastboot reboot` → `#30-postmarketOS`, `card1-DSI-1`, DECON `übernommen`, 13 Domänen off, `dpu`/`disp` on (Display an), keine Modulfehler.
- **Stand:** r29 geflasht. Phase 5d (5d.1 + 5d.2) abgeschlossen.

## 2026-10-14 08:20–08:45 – Roadmap C (WLAN/BT): Machbarkeits-Spike (nur lesend)
- **Vorher:** Phase 5e.1 (90 Hz) im Brainstorming begonnen, auf Wunsch des Nutzers zurückgestellt; Befunde in `docs/phase5/2026-10-14-phase5e1-90hz-notizen.md`.
- **Gerät (r29, `#30`, ohne root, nur lesend):** Regler `vdd085_pcie1`/`vdd18_pcie1` (und pcie0) `disabled`, keine PCI-Geräte (`/sys/bus/pci` vorhanden). Keine Schreibzugriffe.
- **Quellen:** Android `soc/gs` + `devices/gs101` (android-gs-raviole-6.1-android16), `bcmdhd/bcm4389`, nach `quellen/` geklont; Stock-`vendor.img` per `debugfs` gelesen, WLAN/BT-Firmware nach `stock/fw-wlan-bt/`.
- **Ergebnis:** BCM4389 C1 an PCIe1 (HSI2), BT über APM-USI1-UART; Mainline hat Takte/Pinctrl/Regler/PMU-SMC/DWC, aber keinen gs101-PCIe-Treiber; pmaports-MR !9368 zeigt WLAN auf dem Pixel 6a mit Downstream-Code. Bericht `docs/wlan/2026-10-14-wlan-spike.md`.

## 2026-10-14 09:10 – C.1 PCIe-Link: Vorab-Tests (angekündigt, nur lesend, r29 geflasht)
- **V1** `clk_summary`: Zustand der CMU_HSI2-PCIe-Gates. **V2** PMU per SMC-Regmap-debugfs: 0x3ec4 (PHY-Isolation PCIe1), 0x3C10 (TCXO); CMU_HSI2 (0x14400000) per `/dev/mem` nur vorhandene PCIe-Register (`reg-probe.py CMU_HSI2`). **V3** S2MPU HSI2 (0x14480000) nur die bestätigten v1-Register (`reg-probe.py S2MPU_HSI2`).
- **Risiko:** Hänger (Hard-Reset durch Nutzer), r29 ist geflasht; letzte `LESE`-Zeile in `~/reg-probe.log` nennt das Register.
- **Ergebnis V1 (08:56, r29):** Alle CMU_HSI2-Bus-Gates der PCIe-Blöcke zeigen in `clk_summary` `N`, die `phy_refclk_in`-Gates und `mout_hsi2_pcie_user` `Y`. **Aber:** CMU_HSI2 läuft in Mainline mit `auto_clock_gate` – `enable`/`disable` sind NOPs, `N` heißt nur „Leerlauf“ (`samsung_auto_clk_gate_is_en`). Gate-Register alle `0x00200000` (MANUAL = 0 → Hardware-Gating per Q-Channel), QCH `0x003F0002`.
- **Ergebnis V2:** PMU 0x3C10 = `0x00000F0F` (TCXO-Bits 0x40C gesetzt), **0x3ec4 = 0 (PHY PCIe1 isoliert)**, 0x3ec0 = 0. CMU_HSI2 `CONTROLLER_OPTION` = `0xF1000000` (Bit 28 an), `PLL_CON0_MUX_CLKCMU_HSI2_PCIE_USER` = `0x10`.
- **Ergebnis V3 (09:00):** S2MPU HSI2 VERSION `0x11000000` (v1.1), **CTRL0 = 0 (abgeschaltet → DMA ungehindert)**, CTRL1 3, CFG 0, INFO 0x40. **Hänger beim Lesen von STATUS (+0x68)** → Watchdog-Neustart nach < 1 min (Nutzer bemerkte nur kurz nichts; `uptime` 0 min, r29 `#30`). Skript sperrt STATUS für HSI2. Log `docs/wlan/2026-10-14-vorab-c1/`.

## 2026-10-14 09:45 – C.1: r30 auf dem Gerät (angekündigt)
- **Stand:** Kernel `15d0c0089` (Treiber `pcie-gs101`, KUnit 6/6, Spec-Abgleich mit 2 Fixes: `elbi` doppelt angefordert, IRQ-Status vor Freigabe quittieren) + `4bc56366e` (DT); pmaports `e2d82e0b2a`, pkgrel 30, APK sha256 `ed9891f6…`.
- **Vorhaben:** `blacklist pcie_gs101` vorab, r30 per apk installieren und RAM-booten, dann `modprobe pcie_gs101` von Hand, Link/MMIO/Aus-An prüfen (Plan Task 3).
- **Risiko:** Hänger beim ersten PCIe-Zugriff → Power-Taste lang; geflasht ist r29 (dann r30-Module auf dem Rootfs → kein Bild, SSH geht). Die Sperre verhindert eine Hänger-Schleife beim nächsten RAM-Boot.
- **Ergebnis r30 (09:44, RAM, `#31`):** Sperre wirkt (Modul nicht geladen, keine PCI-Geräte). `modprobe pcie_gs101` → Probe sauber gescheitert: `Bereich „cmu“ fehlt` (-EINVAL), **kein Hänger, nichts eingeschaltet**. Ursache: `soc@0` hat `ranges = <0x0 0x0 0x0 0x40000000>` (nur 1 GB) – das Config-Fenster 0x60FFE000 liegt außerhalb, `of_address_count()` bricht beim 5. `reg`-Eintrag ab, „config“ und „cmu“ fehlen. `dtc` prüft das nicht.
- **Fix r31:** zweiter `ranges`-Eintrag `<0x60000000 0x0 0x60000000 0x1000000>` in `soc@0` (Kernel `d9b242629`), pkgrel 31, APK sha256 `78e792fc…`.
- **Ergebnis r31 (09:49, RAM, `#32`):** `modprobe pcie_gs101` → `Link oben: Gen2 nach 1 Versuch(en), PLL 1 CDR 1 OC 1`, `PCIe Gen.2 x1 link up`; Root-Port `144d:eced` (BAR0 1 MB), **WLAN-Chip `14e4:4441`** Klasse 0x028000, BAR0 64 KB @0x60400000, BAR2 4 MB @0x60000000; beide 5.0 GT/s x1. **ChipCommon-ID über BAR0 = `0x10034389` → Chip 0x4389, Revision 3** (MMIO geht). debugfs: L0, 0 Abbrüche/Timeouts; IRQ 143 (GIC 541) „gs101-pcie, PCIe PME, aerdrv, PCIe bwctrl“ Zähler 0; keine ASPM-Meldung. Regler `wlan-en`/`vdd085_pcie1`/`vdd18_pcie1` an (je 1 Nutzer). Auszug `docs/wlan/2026-10-14-c1-geraet/r31-an-status-regs.txt`.
- **Aus/An:** 10× unbind/bind unter UFS-Last (dd von `/dev/loop0p2` mit drop_caches) und parallelem debugfs-Lesen: jedes Mal 2 Geräte, Link im 1. Versuch, kein UFS-Fehler, keine PME-Warnung. 10× `modprobe -r`/`modprobe`: jedes Mal aus 0 / an 2; nach `modprobe -r` alle drei Regler `disabled`. 22 Link-Aufbauten, 0 Fehlversuche, keine Fehlerzeilen.
- **Laden beim Start (09:51, r31 RAM, Sperre entfernt):** `pcie_gs101` automatisch geladen, genau ein Aufbau `Link oben: Gen2 nach 1 Versuch(en)`, kein `-EPROBE_DEFER` beim PCIe (andere Geräte warten wie immer auf PMIC-Regler). **Stand:** r31 RAM-gebootet, geflasht ist r29.

## 2026-10-14 09:59–10:25 – C.1: Rückschritte und Strom (r31 RAM)
- **Rückschritte:** UFS 1 GB schreiben/Cache leeren/lesen – gleiche sha256; Display 5× aus/an (Nutzer: Bild normal), DECON Inits 7 Fehler 0; glmark2 **851**; Kernel-Fehlerliste gegen r29 (#30): nur `exynos5_usb3drd_phy … PLL lock` neu im Vergleich – kam auch unter #29/#30 vor, früh im Start vor dem PCIe-Modul.
- **Strom Display aus** (Logger als root-Unit per `systemd-run`, `nohup` überlebt das Sitzungsende nicht): **Chip an 274,6 mA** (Median 272,5, 103 Werte) – **Chip aus (modprobe -r, Regler aus) 192,1 mA** (Median 191,6, 109 Werte) → **WLAN-Chip + Link L0 ohne ASPM ≈ +82 mA**. Logs `docs/wlan/2026-10-14-strom-r31-chip-{an,aus}.log`.
- **Abschluss-Review:** kein kritischer Befund; Fixes r32 (IRQ nur eigene Bits, Link-Abbruch einmalig, LTSSM vor Aufbau aus), KUnit 8/8; Kernel `0b051f8c0`, pmaports `e033eedaf9`, APK sha256 `daea7cb7…`.
- **r32 (10:32, RAM, `#33`):** Autoload, Link Gen2 x1 im 1. Versuch; IRQ2 weiter 0x30000000 (nicht freigegeben, zählt jetzt nicht mehr als eigen); Kurzlauf 3× unbind/bind unter UFS-Last + debugfs, 3× modprobe -r/modprobe, Chip-ID 0x10034389 – 7 Link-Aufbauten, IRQ-Zähler 0, keine Fehlerzeilen. **Stand:** r32 RAM-gebootet, geflasht ist r29.

## 2026-10-14 10:40–11:05 – C.1 Nutzungsphase (r32 RAM) / C.2 Spike vorbereitet
- **C.2 Brainstorming:** Ziel WPA2, WPA3, Enterprise, Hotspot (Hotspot als C.2b). Entscheidung Nutzer: erst **brcmfmac-Spike** (Wegwerfcode), dann Treiberwahl.
- **Spike vorbereitet (ohne Gerät):** Kernel-Zweig `spike-brcmfmac` (`5afe049c4`: BCM4389 `0x4389`/PCIe `0x4441`, RAM-Basis 0x200000, `WCC_SEED`), pmaports-Zweig `spike/brcmfmac` (`1822cec321`: Patch 0012, `BRCMFMAC=m`, `BRCMFMAC_PCIE=y`, `BRCMDBG=y`, pkgrel 33). Firmware aus Stock unter brcmfmac-Namen in `stock/fw-wlan-bt/brcm/` (Firmware `fw_bcmdhd.bin`, NVRAM `bcmdhd.cal_ROW`, CLM `bcmdhd_clm.blob_ROW`). Beide Bäume danach zurück auf `master` bzw. `local/x1-akku` (r32).
- **Freigabe Nutzer:** […] (bedingt: Nutzungsphase bis 11:05 ohne Befund).

## 2026-10-14 10:50–12:00 – C.1: r32 geflasht; Neustart landet in Fastboot – Ursache: A/B-Merker „successful“ fehlt
- **Flashen r32** (Freigabe „ja, flash r32“ bzw. „flashe jetzt“; Nutzungsphase auf Wunsch nach 17 min ohne Befund verkürzt): `fastboot flash boot_a`/`vendor_boot_a` (`cb47e893…`/`07828dd7…`), Slot a, `#33` läuft, Link oben.
- **Neustarts:** Nr. 1 und 2 ok, ab Nr. 3 landet **jeder einfache Neustart in Fastboot**, `enter-reason: BL1 requested`; `fastboot reboot` startet pmOS normal.
- **Eingrenzung (systematisch):** nicht `pcie_gs101` (auch mit entladenem Modul), nicht `gpp14-2` (Register vollständig auf r29-Werte gesetzt – weiter Fastboot), nicht `SYSIP_DAT0` (0), nicht MAX77759-nvmem (`reboot-mode` 0x80000000). Testkernel r34/r35/r36 (ohne C.1-DT/ohne ranges-Fix/`pcie_1` disabled) und r29 starteten neu – **aber alle waren RAM-gebootet**; **r32 im RAM gebootet startet ebenfalls normal neu (2/2)** → Ursache ist der Start **aus Slot a**, nicht der Kernel/DT.
- **Ursache belegt:** `devinfo` (`/dev/sdd1`, Format AOSP `gs-common/bootctrl/1.2/DevInfo.h`): Magic `DEVI`, Version 3.15; **Slot a: `retry_count` 0, Flags 0x0c (active, fastboot_ok, successful = 0)**; Slot b: 0x03 (unbootable, successful). Android setzt nach jedem Start `successful = 1` (`markBootSuccessful`), pmOS nie; nach dem Flashen gibt der Bootloader wenige Versuche, danach bleibt jeder normale Start aus Slot a in Fastboot. Kein C.1-Fehler – latent seit dem ersten pmOS-Flash (früher nur 1–2 normale Neustarts je Flash).
- **Aufgeräumt:** Test-Zweige `test-reboot-v1..3` / `test/reboot-v1..3` gelöscht, Rootfs wieder r32.
- **12:05 angekündigt (Freigabe Nutzer: Option A):** `devinfo` komplett sichern (`stock/devinfo-backup-2026-10-14.bin`), dann Offset 49 (Slot a, Flags) `0x0c` → `0x0e` (successful = 1) per `dd conv=notrunc`, zurücklesen, Neustarttest. Rückweg: Byte zurückschreiben bzw. `fastboot set_active a`.
- **Einmal-Fix (12:03):** Offset 49 `0x0c` → `0x0e` (BusyBox-`dd` kennt `oflag=sync` nicht → `conv=notrunc,fsync`), Sicherung `stock/devinfo-backup-2026-10-14.bin` (8192 Byte, sha256 `0371f03a…`). **3/3 einfache Neustarts aus Slot a → pmOS**, Link jedes Mal oben.
- **Dauerhaft: Dienst `oriole-mark-boot-successful`** (Gerätepaket `device-google-oriole` pkgrel 8, Skript `/usr/libexec/…`, Unit fest aktiviert über `multi-user.target.wants`): prüft Magic `DEVI` + Version ≥ 3.3, genau ein aktiver Slot, setzt nur das `successful`-Bit (1 Byte), schreibt nicht, wenn schon gesetzt. Tests `scripts/test-mark-boot-successful.sh` (22/22 auf Host und BusyBox-ash, Kopien). **Gerät:** Byte auf 0x0c zurück (Zustand nach Flash) → `fastboot reboot` → Dienst „Slot a als erfolgreich markiert (Flags 12 → 14)“ → einfacher Neustart → pmOS, Dienst „schon erfolgreich“ (kein Schreiben). Notschalter `systemctl mask oriole-mark-boot-successful`.
