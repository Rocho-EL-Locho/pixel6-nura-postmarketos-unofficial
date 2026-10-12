---
name: oriole-recovery
description: Das Pixel 6 (google-oriole) von postmarketOS zurück auf Stock-Android bringen oder aus einem Bootloop retten. Verwenden bei „zurück zu Android“, „Stock-Firmware“, „Handy bootet nicht mehr“, „Bootloop“, „Factory-Image flashen“, „Bootloader sperren“.
---

# oriole-recovery

Der Rückweg per `flash-all.sh` wurde am 2026-10-12 einmal real ausgeführt (Juli- → Oktober-Firmware, exit 0, 199 s, Android startete bis zur Einrichtung). Die Wiederherstellung *aus postmarketOS heraus* ist noch nicht getestet, nutzt aber denselben Befehl.

## Regeln
- `flash-all.sh` löscht ALLE Daten (`fastboot -w update`) und überschreibt postmarketOS komplett. Nur nach ausdrücklicher Freigabe.
- **Bootloader NIE sperren (`fastboot flashing lock`), solange nicht Stock-Android installiert ist UND erfolgreich gebootet hat.** Ein gesperrter Bootloader mit fremder Software kann das Gerät unbrauchbar machen.
- Kabel während des Flashens nicht abziehen (kritisch v. a. beim Bootloader-Schritt).

## 1. In den Fastboot-Modus
- Hardware: Power + Lautstärke-runter gedrückt halten, bis „Fastboot Mode“ erscheint.
- Aus laufendem pmOS: siehe Skill `oriole-flash`, Abschnitt „In den Fastboot-Modus kommen“.
- Prüfen: `fastboot devices` → `SERIENNUMMER	 fastboot`

## 2. Image prüfen
```
cd ~/Projekte/Pixel6/stock && sha256sum -c SHA256SUMS
```
Erwartet: `oriole-cp3a.261005.002.a1-factory-1257b58e.zip: OK`. Entpackt liegt es unter `stock/oriole-cp3a.261005.002.a1/`.
Neueres Image: https://developers.google.com/android/images#oriole – Zeile „oriole“, passende Build-Nummer, SHA-256 in `SHA256SUMS` eintragen.

## 3. Komplett zurück zu Stock (Freigabe nötig)
```
cd ~/Projekte/Pixel6/stock/oriole-cp3a.261005.002.a1 && ./flash-all.sh
```
Flasht Bootloader, Radio, dann alle Partitionen inkl. `boot`, `vendor_boot`, `dtbo`, `vbmeta` (Original) und löscht `userdata`. Danach Android bis zum Einrichtungsbildschirm starten lassen.

## 4. Teilweise Reparatur (Android-Partitionen einzeln, Freigabe nötig)
Aus `image-oriole-*.zip` entpacken (`unzip … dtbo.img vbmeta.img boot.img vendor_boot.img`), dann z. B.:
```
fastboot flash dtbo  stock/oriole-cp3a.261005.002.a1/dtbo.img
fastboot flash vbmeta stock/oriole-cp3a.261005.002.a1/vbmeta.img
```

## 5. Bootloader wieder sperren (optional, nur auf Wunsch)
Erst wenn Stock-Android nach Schritt 3 sauber bootet: `fastboot flashing lock` – löscht erneut alle Daten.

## Alternative
Android Flash Tool im Browser (Chrome/Chromium): https://flash.android.com
