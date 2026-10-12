---
name: oriole-flash
description: postmarketOS (Nura) für das Pixel 6 (google-oriole) bauen, installieren, im RAM booten oder dauerhaft flashen. Verwenden bei „neu bauen“, „flashen“, „Kernel testen“, „Image aktualisieren“, „Paket ändern“, „debug-shell einschalten“, „bootet nicht / springt zurück in Fastboot“.
---

# oriole-flash

Alle Befehle wurden am 2026-10-12 auf dem Gerät verifiziert (siehe `logbuch.md`).

## Regeln
- Schreibende Gerätebefehle (`pmbootstrap flasher flash_*`, `fastboot flash/erase`) nur nach ausdrücklicher Freigabe durch den Nutzer – exakten Befehl vorher zeigen.
- Jeder Versuch → `logbuch.md` (Befehl, Ergebnis, Boot-Stufe).
- pmbootstrap-Befehle außerhalb der Claude-Sandbox ausführen (`dangerouslyDisableSandbox`), sonst scheitern Chroot/sudo.
- Lange Beobachtungsschleifen vermeiden: Befehle kurz halten, dann den Nutzer fragen, was das Display zeigt. Schreibt der Nutzer während eines laufenden Befehls, wird dieser abgebrochen – Teile können trotzdem schon gelaufen sein.

## Voraussetzungen (einmalig erledigt, nur prüfen)
- `vbmeta_a` = `stock/vbmeta-noverify.img` (Original-vbmeta mit flags=3). **Ohne das lehnt der Bootloader jedes pmOS-Image ab** und springt mit `enter-reason: reboot bootloader` zurück (`fastboot getvar enter-reason`). Neu flashen: `fastboot flash vbmeta ~/Projekte/Pixel6/stock/vbmeta-noverify.img`. `fastboot flash --disable-verification …` ist in fastboot 37 kaputt.
- `dtbo_a` ist gelöscht (`fastboot erase dtbo`).

## Ablauf
1. **Virenscanner-Workaround** (nach jedem `pmbootstrap zap` und vor `install`):
   `~/Projekte/Pixel6/scripts/virenscanner-workaround.sh`
2. **Paket ändern** (im pmaports-Klon, Branch `local/oriole`): Datei ändern, `pkgrel` erhöhen, dann
   ```
   pmbootstrap checksum device-google-oriole
   git -C ~/Projekte/Pixel6/pmaports commit -am "local: …"
   pmbootstrap build --lax device-google-oriole
   ```
   **Immer `--lax`** – strikte Builds löschen den native-Chroot samt Virenscanner-Wrapper.
3. **Installieren** – der Nutzer im eigenen Terminal (Passwortabfrage):
   `cd ~/Projekte/Pixel6/pmaports && pmbootstrap install`
4. **Prüfen:**
   ```
   pmbootstrap export
   grep -a -c "pmos.debug-shell" /tmp/postmarketOS-export/boot.img /tmp/postmarketOS-export/vendor_boot.img
   pmbootstrap chroot -r -- apk info -v | grep -E "^(linux-postmarketos-gs101|device-google-oriole)-"
   unpack_bootimg --boot_img /tmp/postmarketOS-export/vendor_boot.img --out /tmp/vb --format mkbootimg   # zeigt --vendor_cmdline
   ```
   Die Kernel-cmdline steht in `vendor_boot.img` (`vendor_cmdline`), `boot.img` enthält nur den Kernel.
5. **RAM-Boot (nichts wird geschrieben):** Handy im Fastboot-Modus, dann
   `pmbootstrap flasher boot`
   (= `fastboot stage vendor_boot.img` + `fastboot boot boot.img`; `--cmdline` wirkt dabei NICHT → Kernel-Parameter über `kernel-cmdline.conf` im Gerätepaket.)
6. **Rootfs dauerhaft:** `pmbootstrap flasher flash_rootfs` → `userdata` (sparse, ~18 s).
7. **Kernel dauerhaft:** `pmbootstrap flasher flash_kernel` → `boot_a` + `vendor_boot_a`. Danach `fastboot reboot`.
   `pmbootstrap flasher flash_vbmeta` NICHT verwenden (schreibt leeres vbmeta; vbmeta-noverify reicht).

## In den Fastboot-Modus kommen
- Aus laufendem pmOS (Nutzer, wegen sudo-Passwort), dabei Lautstärke-runter halten:
  `ssh -t user@172.16.42.1 sudo systemctl reboot --reboot-argument=bootloader`
- Aus der Initramfs-Debug-Shell: Nutzer hält Lautstärke-runter, dann
  `{ sleep 2; echo 'reboot -f'; sleep 2; } | telnet 172.16.42.1`
- Hardware: Power + Lautstärke-runter gedrückt halten.

## Debug-Shell ein-/ausschalten
- Ein: `git -C ~/Projekte/Pixel6/pmaports cherry-pick 3ecafa9992`, `pkgrel` auf einen neuen, höheren Wert setzen, `pmbootstrap checksum device-google-oriole`, committen, bauen (`--lax`), installieren. Shell danach per `telnet 172.16.42.1` (Root ohne Passwort, nur über USB – nach Gebrauch wieder ausschalten).
- Aus: den Cherry-Pick per `git revert` zurücknehmen, `pkgrel` erneut erhöhen (muss höher sein als die installierte Version), checksum, committen, bauen, installieren. Prüfen: `grep -a -c pmos.debug-shell …` → 0.
- In der Debug-Shell: `pmos_continue_boot` bootet weiter, `cat /pmOS_init.log` zeigt das Initramfs-Log.

## Diagnose „springt zurück in Fastboot“
1. `fastboot getvar enter-reason` → `reboot bootloader` = Bootloader hat abgelehnt (fast immer AVB/vbmeta), nicht der Kernel.
2. Gegenprobe ohne Schreiben: Original-`boot.img`/`vendor_boot.img` aus `stock/…/image-oriole-*.zip` per `fastboot stage`/`fastboot boot` starten und mit den pmOS-Images kreuzen.
