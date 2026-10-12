---
name: oriole-ui
description: Phosh-Oberfläche und Touch auf dem Pixel 6 (google-oriole) prüfen und reparieren. Verwenden bei „Bildschirm schwarz“, „Phosh startet nicht“, „Touch geht nicht“, „Touch falsch“, „Tastatur zu klein/gequetscht“, „alles zu klein“, „Oberfläche träge“, „Display geht nicht mehr an“, „SSH weg nach dem Entsperren“, „Sprache Deutsch“.
---

# oriole-ui

Verifiziert am 2026-10-12 (siehe `logbuch.md`, Phase 2). Gerätepaket `device-google-oriole` ab pkgrel 4 enthält die Korrekturen.

## Grundlagen
- Display: simpledrm (`/dev/dri/card0`, Anschluss `Unknown-1`, 1080×2400), Software-Rendering (llvmpipe) – „etwas zäh“ ist normal, besser erst mit GPU-Treiber (Roadmap D).
- simpledrm meldet eine **falsche Panelgröße (285 × 635 mm)**. Folgen und Korrekturen (im Gerätepaket):
  - zu kleine Darstellung → `/etc/phosh/phoc.ini` mit `[output:Unknown-1] scale = 2.5` (phoc liest `/etc/phosh/phoc.ini` statt `/usr/share/phosh/phoc.ini`, siehe `phosh-session`).
  - gequetschte Bildschirmtastatur (Stevia) → `mobi.phosh.osk scaling=[]` per `/usr/share/glib-2.0/schemas/90_google-oriole.gschema.override`.
- Touch: `fts` = `/dev/input/event1`, Koordinaten exakt 0–1079 × 0–2399, keine Kalibrierung nötig.
- Login: greetd + phrog; PIN = Passwort von `user` (= sudo-Passwort).
- Bildschirmtastatur: **Stevia** (`phosh-osk-stevia`), nicht Squeekboard.
- Kein Akkutreiber: Akkuanzeige zeigt 0 % (nur `tcpm-source-psy`) – Handy am Kabel lassen (Roadmap B).

## Zustand prüfen (SSH, siehe Skill `oriole-ssh`)
```
ssh user@172.16.42.1 'uptime; systemctl is-active greetd; pgrep -a phoc; pgrep -a phosh; systemctl --failed --no-legend'
ssh user@172.16.42.1 'journalctl -b --no-pager -t phoc | grep -i "Output .Unknown-1. added"'   # zeigt gemeldete mm
```
Erwartet: `active`, Prozesse `phoc`, `phosh`, `phosh-osk-stevia`. Bekannte harmlose Fehler: `plymouth-start.service`, `systemd-firstboot.service`.

## Benutzer-Einstellungen per SSH lesen/setzen (Sitzung von user)
```
ssh user@172.16.42.1 'export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus; gsettings get mobi.phosh.osk scaling'
```
Gilt nur, wenn die Phosh-Sitzung läuft (nach dem Entsperren bzw. Autologin). Was hilft, dauerhaft ins Gerätepaket (Skill `oriole-flash`).

## SSH weg nach dem Entsperren
Phosh fragt nach dem Entsperren nach dem USB-Modus (`usb-moded-notify`). **Immer „Developer“ wählen** – MTP/Laden schaltet das USB-Netz ab (Log: `usb-signaller … set_mode(mtp_ffs_mode)`). Standard laut `/usr/lib/usb-signaller/usb-signaller.toml`: `developer_mode`.

## Touch prüfen (Nutzer, sudo)
```
ssh user@172.16.42.1 'grep -B1 -A6 "Name=\"fts\"" /proc/bus/input/devices'      # → H: Handlers=… eventN
ssh -t user@172.16.42.1 'sudo timeout 20 evtest /dev/input/event1 | grep -E "ABS_MT_POSITION|Min|Max"'
```
In 20 s oben links und unten rechts tippen. Erwartet ≈ (0,0) und ≈ (1079,2399). Gespiegelt/gedreht → udev-Regel `LIBINPUT_CALIBRATION_MATRIX` im Gerätepaket (bisher nicht nötig).

## Skalierung testen (Nutzer, sudo)
⚠️ `/etc/phosh/phoc.ini` gehört seit pkgrel 3 zum Gerätepaket. Ein Test überschreibt die Paketdatei; bei späteren Paket-Updates legt apk dann nur `phoc.ini.apk-new` ab und die Paketänderung greift nicht. Nach dem Test: gewünschten Wert ins Gerätepaket übernehmen und die Datei zurücksetzen mit `ssh -t user@172.16.42.1 sudo apk fix device-google-oriole`.
```
ssh -t user@172.16.42.1 'sudo mkdir -p /etc/phosh && printf "[output:Unknown-1]\nscale = 2.5\n" | sudo tee /etc/phosh/phoc.ini >/dev/null && sudo systemctl restart greetd'
```
Neustart von greetd beendet die Sitzung → neu entsperren, USB „Developer“ wählen.

## Display wird dunkel
Leerlauf dimmt/schaltet ab; kurz Power drücken → Sperrbildschirm (verifiziert).

## Deutsch (nach jeder Neuinstallation nötig, Nutzer)
```
ssh -t user@172.16.42.1 'sudo localectl set-locale LANG=de_DE.UTF-8 && sudo localectl set-x11-keymap de && sudo reboot'
```
pmbootstrap 3.12.0 kann `de_DE` bei der Installation nicht (fehlende `/etc/profile.d/10locale-pmos.sh`) – daher Installation mit `en_US.UTF-8`.

## Noch nicht benötigt (aus dem Plan, ungetestet)
- Display schwarz wegen GL/EGL: phoc mit `WLR_RENDERER=pixman` per Drop-in `/etc/systemd/system/greetd.service.d/pixman.conf` – war nicht nötig, phoc rendert mit llvmpipe.
