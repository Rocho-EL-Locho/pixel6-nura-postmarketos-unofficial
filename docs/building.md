# Nachbauen, fehlende Dateien und Lizenzen

## Aufbau

- `patches/pmaports/`: alle Änderungen an [pmaports](https://gitlab.postmarketos.org/postmarketOS/pmaports) der Reihe nach, anzuwenden
  auf Commit `ec98dddc8d525c874603a8e91ae6113d2b0c66d1` mit `git am patches/pmaports/*.patch`. Die Kernel-Patches liegen darin unter
  `device/testing/linux-postmarketos-gs101/`.
- `cpif/`: Googles Modemtreiber, angepasst. `tools/`, `scripts/`: Werkzeuge, Dienste und Messskripte.
- `docs/`, `logbuch.md`: Befunde, Pläne und der Verlauf aller Versuche.

Nach dem Anwenden stimmen die Prüfsummen in den `APKBUILD`-Dateien nicht, weil fremde Dateien fehlen (siehe unten). Erst die Dateien
ergänzen, dann je Paket `pmbootstrap checksum <paket>`, danach `pmbootstrap build --arch aarch64 <paket>`.

## Was fehlt

**Dateien von Google, Broadcom und Cirrus** dürfen hier nicht stehen. Sie stammen aus dem
[offiziellen Factory-Image](https://developers.google.com/android/images) `CP3A.261005.002.A1` für oriole, Partition `vendor`. Welche Datei
woher kommt, steht am Anfang des jeweiligen `APKBUILD`.

| Paket | Fehlt |
|---|---|
| `firmware-google-oriole-{audio,bt,haptics,sensors,wlan}` | Firmware und Einstellungen |
| `gnss-google-oriole` | `android-gnss-root.tar.gz`, `dummy.pol` (`scripts/export-gnss.sh`) |
| `gcam-google-oriole` | `gcam-oriole.tar.gz` (`scripts/export-gcam.sh`) |
| `modem-google-oriole` | `android-modem-root.tar.gz`, `props.vorgabe` (`tools/modem/umgebung-bauen.sh`, `scripts/export-modem.sh`) |
| `temp/libcamera` | Kameraabstimmung `imx355.yaml`, `imx386.yaml`, `s5kgn1.yaml` (`tools/lyric-tuning/`) |

**Freie Dateien, die sich erzeugen lassen:** `cpif-oriole.tar.gz` aus `cpif/` (`scripts/export-cpif.sh`) und `bcmdhd4389-3c27c64d.tar.gz` aus
Googles Repo `kernel/google-modules/wlan/bcmdhd/bcm4389`, Commit `3c27c64d` (`scripts/export-bcmdhd.sh`).

**Rohprotokolle** (`*.log` und ähnliche) und Angaben zu einzelnen Geräten und Netzen wurden aus dem Verlauf entfernt oder ersetzt.
Manche Verweise in den Texten führen deshalb ins Leere.

## Warnungen

- Modemdaten (`efs`, `efs_backup`, `modem_userdata`, `persist`) zuerst sichern und nie beschreiben. Darin liegen IMEI und Funkabgleich,
  sie lassen sich nicht ersetzen.
- Den Bootloader nie sperren, solange kein originales Android installiert ist.
- Notrufe wurden nie getestet.

## Lizenzen

- Kernel-Patches, Kernelmodule und `cpif/`: GPL-2.0-only, soweit in der Datei nichts anderes steht. Vieles ist aus Googles und Samsungs
  GPL-Quellen für Android übernommen.
- Übrige eigene Skripte und Programme: GPL-3.0-or-later, soweit in der Datei nichts anderes steht.
- Änderungen an bestehenden Paketen und Programmen: Lizenz des jeweiligen Projekts.
- Die Anrufsteuerung (`tools/modem/ims.py`) und die Tonsteuerung im Gespräch bauen auf
  [pixel6-mainline-nura](https://github.com/TheNoswad/pixel6-mainline-nura) von TheNoswad auf (GPL-3.0-or-later).

Die Lizenztexte liegen in [LICENSES/](../LICENSES/).
