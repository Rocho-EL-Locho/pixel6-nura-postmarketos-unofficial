# Fingerabdruck: Androids Kette läuft (2026-12-17)

**Stand: Sensor, Trusty-Programm und Androids Dienst arbeiten auf postmarketOS zusammen. Bisher nur im Trockenlauf, es wurde nichts
dauerhaft geschrieben.** Grundlage: [Machbarkeit](2026-12-17-fingerabdruck-machbarkeit.md). Werkzeuge: `tools/fingerabdruck/`.

| Schritt | Ergebnis |
|---|---|
| F.0 Sicherung | ✅ RPMB (16 MB), `mfg_data` und `persist` liegen in `stock/fingerabdruck/` und `stock/persist/` (nicht im Repo) |
| F.1 Kernel | ✅ `goodix_fp` (Patch 0215, r319): Reset gpp4-3, Interrupt gpa9-2, L27M, Takte. Nur im RAM gestartet |
| F.2 Trusty | ✅ nimmt `g6.app` an („passed policy“), auch bei entsperrtem Bootloader |
| F.3 Sensor | ✅ erkannt: Goodix G6 („delmar_t“), Mitte 540/1769, Radius 113, höchstens 5 Finger |
| F.4 Licht | ✅ LHBM im Panel-Treiber (Patch 0216, r320), sysfs `lhbm`. Bild noch nicht von Auge geprüft |
| F.5 Anlernen | Freigabe vom Gatekeeper geht; braucht Schreiben in Trustys Speicher und einen Finger |
| F.6 Alltag | Dienst `oriole-finger` mit `fprintd`-Schnittstelle geschrieben, noch nicht erprobt |

## Aufbau

```
Sperrbildschirm, PAM ── D-Bus (fprintd) ── oriole-finger ── fp-bruecke ── Binder ── Goodix-Dienst ── Trusty (g6.app) ── SPI ── Sensor
                                              │  │              └─ IDisplay: heller Fleck → sysfs lhbm
                                              │  └─ Touchscreen: Finger über dem Sensor?
                                              └─ freigabe.py: Gatekeeper und Keymaster in Trusty
speicher.py ── Trustys Speicher: persist/ss (Dateien) und RPMB (UFS)
```

- **`speicher.py`** ersetzt Androids `storageproxyd`. Vorgabe ist der Trockenlauf: RPMB-Schreiben wird abgelehnt, Dateien ändern sich nur im
  RAM. Den RPMB-Schlüssel setzt es nie. `/dev/bsg/0:0:0:49476` reicht, `CHR_DEV_SG` ist nicht nötig. Befehl `0x1e` (Googles Erweiterung)
  ist Trustys Bereit-Meldung und muss mit „in Ordnung“ beantwortet werden. Sonst bleiben Trustys Ports bis zum Neustart belegt.
- **`freigabe.py`**: Der Gatekeeper signiert nur, wenn der Keymaster seit dem Start eingerichtet ist (`CONFIGURE`, danach der gemeinsame
  Schlüssel; bei Android macht das `keystore2`). Als Geheimnis dient ein Zufallswert nur für root. Wer Finger anlernen darf, entscheidet polkit.
- **Dienstverwalter:** Er braucht `libbinder.so` aus `system` (die Fassung aus `vendor` spricht mit `/dev/vndbinder`) und VINTF-Einträge
  für jeden Dienst. `IPower` gibt es als leeren Platzhalter, sonst wartet der Goodix-Dienst 5 s.

## Befunde

- **Takte:** Der Sensor hängt an USI0 von PERIC1 (0x10D10000). Der Bus gehört Trusty und arbeitet mit dem gesicherten DMA (SPDMA). Linux
  hielt beide für unbenutzt und schaltete ihre Takte ab, Android lässt sie an. Der Treiber hält sie, solange der Dienst läuft.
  **Ohne geöffnetes `/dev/goodix_fp` nie das Trusty-Programm den Sensor ansprechen lassen.**
- **Trustys Speicher auf `persist` ist leer:** Das Dateisystem ist gültig, enthält aber keine Datei, auch keine Kalibrierung. Vermutlich
  wurde es beim Entsperren oder Flashen im Oktober geleert (nicht belegt). Ein Überschreiben kann dort also nichts Bestehendes zerstören.
- **Die Werkskalibrierung liegt noch in `mfg_data`** (gut 1 MB, signiert), aber mit der Markierung „schon übertragen“ (Byte 8 und 9).
  Androids Dienst überträgt sie nur ohne diese Markierung. Mit einer Kopie ohne Markierung meldet Trusty „Calibration signature matches“
  und will sie speichern. Das Original bleibt unverändert.
- Der Gatekeeper führt seine Merker im RPMB (Block 90), der Fingerabdruck seine Dateien in `persist/0` (Superblock in RPMB-Block 8).
- RPMB-Zähler vor und nach allen Versuchen: 486910.

## Echter Schreibzugriff

Trusty schützt `persist/ss/0` mit einem Zähler im RPMB, der sich nicht zurückdrehen lässt. Nach dem ersten echten Schreiben passt die
Sicherung von `persist/ss` nicht mehr zum RPMB. Deshalb immer mit dem **Original** auf `persist` arbeiten, nie mit einer Kopie. Dann bleibt der
Zustand so stimmig, als hätte Android geschrieben.
