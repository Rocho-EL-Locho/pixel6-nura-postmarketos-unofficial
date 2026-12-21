# K.6 – Bildstabilisierung (LC898128), Fotoblitz (LM3644TT), PDAF-Schwellen (gAF): REA und Umsetzung, 2026-12-22

Issue #14. **Nichts davon lief bisher auf dem Handy.** Übersetzt und mit Attrappen bzw. simulierten Szenen geprüft
(§5); Prüfplan in §6.

Quellen: `liblyric_hwl.so` und `libg3a.so` aus dem Vendor-Abbild, Dekompilate `quellen/ois-rea/n-*` und
`quellen/ghidra-lyric` (nicht im Repo), TI-Datenblatt LM3644/LM3644TT
([SNVSA52E](https://www.ti.com/lit/gpn/LM3644)). **Ghidra-Adresse = VA + 0x100000**; `FUN_…` sind Ghidra-Namen,
Datenadressen VA. Kennzeichnung: **[belegt]** aus Dekompilat, Disassembly, Daten oder Datenblatt, **[vermutet]**
Deutung, **[offen]**.

## 0. Kurzfassung

- **OIS:** Der Chip startet seine Firmware selbst aus dem eigenen Flash, liest seinen Kreisel selbst und regelt
  selbst. Android lädt nichts, sondern schaltet nur den Modus um und meldet die Fokusposition [belegt].
- **Blitz:** Android startet ihn per I²C (Register 0x01 = 0x8F), der Strobe-Pin bleibt unbenutzt. Vorblitz =
  Taschenlampenmodus mit 125 mA, Hauptblitz bis 691 mA je LED, Zeitgrenze im Chip 160 ms [belegt].
- **gAF:** Zähler für Vertrauen, gefiltertes Ziel, Schwellen nach Verstärkung und Schärfentiefe, Feinsuche nur bei
  mittlerem Vertrauen [belegt]; als Abschnitt in der Abstimmungsdatei zuschaltbar.
- **Flash des OIS-Chips:** Alle bekannten Schreibwege stehen in §1.4. Der Treiber lässt nur sechs Register durch.

## 1. OIS: LC898128 an `hsi2c_1` @0x24

16-Bit-Registeradresse, 32-Bit-Wert, big-endian. Registertabelle „OIS-LC8981FAMILY“ bei VA 0x13a70a8–0x13a7858.

### 1.1 Einschalten und Kreiselweg [belegt]

- `FUN_00d92c80`: ldo1, ldo2, ldo3 (gemeinsam mit GN1 und AK7377), dann 320 ms warten. **Kein Firmware-Download.** Ein
  Firmware-Abbild (0x75C0 Byte, VA 0x19d685/0x1a4c45) liegt in der HAL, wird im normalen Ablauf aber nicht benutzt.
- Konfiguration der GN1 (`FUN_00d20600`, Variante 0): Der Chip liest seinen **eigenen Kreisel**; es gibt keinen
  Datenweg über den AP. Die Property `persist.vendor.camera.ois_with_system_imu` wird in dieser Variante nicht gelesen.
- Vor jedem Befehl: `0xF100` lesen, bis Bit 24 aus ist, höchstens 20 ms.
- Zustand nach dem Start (`FUN_00d84810`): F010=3, F011=1, F012=0, F013=3, F01C=0, F01F=0.

### 1.2 Modi [belegt] (`FUN_00d87400`, Schreiber `FUN_00d89fb0`)

Nur geänderte Werte, Reihenfolge F010, F011, F012, F013, Winkelgrenze, F01C, F01F; vor jedem Modus außer Standby
zuerst F01F=0.

| Modus | F010 Servo | F012 Zustand | F013 Foto/Video | F01C | F01F |
|---|---|---|---|---|---|
| Off (Linse zentriert) | 3 | 0 | – | 1 | 0 |
| Still | 3 | 1 | 3 | 1 | 0 |
| Movie | 3 | 1 | 2 | 1 | 0 |
| Standby | 0x00030000 | 0 | – | 1 | 3 (zuletzt) |

- Wahl (`FUN_00b09ab0`): OPTICAL_STABILIZATION_MODE fehlt oder ON → Still, bei CAPTURE_INTENT 3/4 (Video) → Movie;
  OFF → Off.
- Beim Streamstart erst der Modus, dann der Sensor (`FUN_00e01120`); beim Stoppen Standby, danach Regler aus
  (`FUN_00e01e60`). Kein eigener Zentrierbefehl: Standby nimmt den Servo weg.
- Fokuskopplung (`FUN_00d83a20`): `F01A` = Fokus-DAC / 4, nur bei Änderung, vor dem ersten Moduswechsel.
- Kreisel neu einmessen (`FUN_00d8eb10`: F015=0, warten auf F120=0x10000000) kommt im Normalbetrieb nicht vor.

### 1.3 Offen

Mindestwartezeit zwischen Moduswechsel und Streamstart, Umrechnung der Hallwerte (`FUN_00d884a0`), Quelle des
SSC-Werts, Zentrierweg für Fehlersuche (`FUN_00d98720`).

### 1.4 Was in Flash/NVM schreibt – nie benutzen

| Weg | Wirkung | Stand |
|---|---|---|
| `FUN_0134fa70` (VA 0x124fa70), Aufrufer `FUN_00d85870(…,1)` (VA 0xc866c0) | schreibt Kreiselverstärkung X/Y samt Werkskalibrier-Merker ins Flash | belegt |
| Fenster 0xC000 (Adresse) / 0xD000 (Wert) auf 0xE07000–0xE07018, 0xE07014, 0xE07554 (=0xAAAAAAAA), 0xE07AA8 (=0x55555555), 0xE074CC, 0xE07664, 0xE07CCC (Schlüssel 0xACD5/0xC5AD) | Flash-Steuerung: Schreibschutz lösen, löschen, schreiben | belegt |
| Firmware-Abbild der HAL über dasselbe Fenster | ersetzt Firmware | Abbild belegt, normaler Ablauf ruft es nicht auf |
| 0xF018 „flash store“, 0xF017 „flash load“, 0xF014 Kalibrierung, 0xF01D Kreiselregister | vermutlich Speichern/Kalibrieren in der Firmware | **vermutet** – vorsorglich gesperrt |
| Leseweg der Kalibrierung `FUN_0134e9e0` (unser `scripts/lc898128-af-kalib.py`) | schreibt nicht ins Flash, lädt aber ein Hilfsprogramm; die Stabilisierung steht bis zum Stromlosmachen | belegt |

`lc898128-af-kalib.py` ab diesem Kernel nur bei geschlossener Kamera benutzen, danach ldo1–3 aus.

**Im Treiber:** eine einzige Schreibfunktion mit Positivliste F010, F012, F013, F01A, F01C, F01F; alles andere −EPERM.
Kein regmap, kein debugfs, kein Rohzugriff.

## 2. Fotoblitz: LM3644TT an `hsi2c_7` @0x63

### 2.1 Strom, Zeit, Register [belegt]

- `FlashDeviceSpec` (VA 0x122e50): Taschenlampe 1,954–360 mA (Raster 2,8), Blitz 10,9–1500 mA (Raster 11,725),
  Vorgaben 57,5 mA (Taschenlampe), 125 mA (Vorblitz), 600 mA (Hauptblitz), je LED.
- Die AE verlangt im Foto 125 mA für den Vorblitz und 700 mA für den Hauptblitz (libg3a, `gabc_rear_normal_photozsl`);
  der Chip rundet auf Stufe 58 = 690,95 mA.
- `FUN_00d7dff0`: 2 ms nach dem Einschalten Kennung 0x0C, Register 0x08 = Zeitcode 3 = **160 ms**.
- `FUN_00d7f0e0` Strom, `FUN_00d7f870` Modus in Register 0x01: aus 0x80, Taschenlampe 0x8B, **Blitz 0x8F**, Strobe 0x27.
  Der Strobe-Weg wird nur mit `vendor.camera.debug.force_flash_control_by_strobe` benutzt.
- Ende: Der Chip schaltet nach der Zeitgrenze selbst ab; `FUN_00d80430` liest das am Modus (Bits 0x0C = 0).
- Schutz (Datenblatt): FLAGS1 0x0A Zeitgrenze, Unterspannung, Übertemperatur, Stromgrenze, Kurzschluss LED/Ausgang;
  FLAGS2 0x0B Temperatur, Überspannung, Eingangsspannung, NTC. Nach einem Fehler bleibt der Chip aus, bis die Merker
  gelesen sind. Das Datenblatt warnt vor Pulsen über 400 ms.

### 2.2 Ablauf [belegt]

`FlashNode` `FUN_00aa7980`, AE-Folge `FUN_00456a50`/`FUN_00461330`:

1. Vorblitz-Anforderung → LED im Taschenlampenmodus mit 125 mA.
2. AE läuft ein, dann AF, dann AWB, dann „fertig“, LED aus.
3. Foto: Hauptblitz mit dem Strom der AE. Registerzugriff beim Bearbeiten der Aufnahme, ohne Kopplung an den
   Bildanfang. **Offen:** mit wie vielen Bildern Vorlauf.

Belichtung mit Blitz (`EvaluateFlashTes`, 0x79de20), je Bildblock, TES = Belichtungszeit × Verstärkung:

```
umgebung  = Helligkeit_ohne / TES_ohne
vorblitz  = max(0, Helligkeit_mit / TES_mit − umgebung)
TES_blitz = 100 / (umgebung + 4,5 · vorblitz)      (10-Bit-Skala)
```

Blöcke, die mit Vorblitz mehr als 1,2-mal so hell sind, zählen 0,8, die übrigen 0,2. Android hat eigene Gewichte für
Antippen (0,2/0,7/0,1) und Gesichter (0,3/0,5/0,2). Automatik: Blitz unter BV −2,54, wieder aus über −2,114.

## 3. PDAF-Schwellen (gAF) [belegt, wenn nicht anders vermerkt]

libg3a `gaf_metric_algos_pd_legacy.cc` (0x8af4e0, 0x8afae0, 0x8afd90, 0x8b0470), `gaf_searchlet_pd.cc` (0x8e57b0,
0x8e6600, 0x8e6e90, 0x8e8780, 0x8e8d20), Abstimmung `gaf_rear_normal_preview`. Logische Linsenschritte (0…324),
Vertrauen 0…1000.

- Vertrauen < 400 → Zähler 0; > 600 → 3; dazwischen +1. Sicher ab 3.
- Ziel gefiltert: K += 0,45 · (Ziel − K), Start an der aktuellen Position.
- f = größerer Wert aus Rauschen (nach Verstärkung) und Schärfentiefe (nach Linsenposition).
- Neu scharfstellen, wenn der Fehler > 6·f ist und die letzten drei Ziele 66 ms lang innerhalb von 20·f liegen.
- Suche: Anteil des Wegs je Schritt nach Tabelle, scharf bei ≤ 13 Schritten, Feinsuche nur bei Vertrauen ≤ 600
  oder Bewegung.
- Vermutet: Der Dreier-Verlauf dient nur der Stabilitätsprüfung; die HAL skaliert das Vertrauen der Bibliothek × 1000.

Bisher galten bei uns Fehler ≤ 80 DAC als scharf und > 200 DAC als neu zu suchen (≈ 7,5 bzw. 19 Schritte); Android sucht
schon ab etwa 64–103 DAC neu, beendet die Suche aber früher.

**Nicht übernommen:** Kreiselbedingung, längeres Warten im Dunkeln, eigene Tabellen für Stativ, Antippen und Gesichter.

## 4. Umsetzung (nur lokal, nichts gepusht)

**Kernel** – `~/Projekte/oriole/.wt/linux-camera-ois-flash`, Zweig `camera-ois-flash` (auf r329):

| Commit | Inhalt |
|---|---|
| `0139035f6` | neuer Treiber `lc898128`: V4L2-Subdev, Steuerelemente „Stabilization Mode“ und „Focus Position“ |
| `e04642537` | `leds-lm3644`: Blitz als LED-Flash-Klasse und V4L2-Flash; `white:torch` bleibt |
| `44d92ac8a` | Gerätebaum: OIS und Blitz an der GN1, Grenzen 690,95 mA und 160 ms |

- Paket-Konfiguration unverändert lassen: `olddefconfig` schaltet `VIDEO_LC898128`, `LEDS_CLASS_FLASH` und
  `V4L2_FLASH_LED_CLASS` selbst ein.
- **Risiko: Alle drei Kameras erscheinen erst, wenn auch `lc898128` und `leds-lm3644` geladen sind** (gemeinsamer
  Notifier des CSIS). Fehlt eines der Module, gibt es gar keine Kamera.
- Solange ein Programm das V4L2-Gerät des Blitzes offen hält, sperrt der Kernel die Taschenlampe in sysfs.
- Neuer Kernel mit alter libcamera: OIS bleibt im Zustand wie bisher (Servo an, keine Stabilisierung).

**libcamera** – `~/Projekte/oriole/.wt/libcamera-ois-flash`, Zweig `ois-flash` (auf 0.8.0-r54):

| Commit | Inhalt |
|---|---|
| `33737e3d` | gAF-Entscheidungen, nur mit Abschnitt `pdaf: gaf:` wirksam |
| `8b528bfc` | OIS: Modus vor dem Streamstart, Fokusposition bei jeder Bewegung, Standby nach dem Stopp; Steuerelement `OpticalStabilizationMode` (Off 0, Still 1, Movie 2; Vorgabe Still) |
| `c99ea81d` | Blitz: `FlashMode` (Off 0, Single 1, Torch 2), `AePrecaptureTrigger`, Algorithmus `Flash`, nur mit Abschnitt `Flash:` wirksam |

Ablauf beim Blitzfoto: Belichtung setzen → 4 Bilder warten → zünden → drittes Bild danach nehmen (sicher ganz
beleuchtet, etwa 100 ms nach dem Zünden, Grenze 160 ms). Die AE übergeht das Blitzbild und die folgenden sechs.

**Eigene Entscheidungen, nicht von Android:** diese Bildzahlen; Einlaufprüfung (3 % über zwei Messungen, höchstens 45
Bilder); Aufteilung erst Zeit bis zur Bildlänge, dann Verstärkung; Tonwertanpassung (LTM) im Blitzbild aus; LED nach dem
Bild sofort aus statt erst nach 160 ms.

**Fehlt noch:** Blitzautomatik, AF-Schritt im Vorblitz, Messung auf Gesichter und Antippen, Sättigungsgrenze. Snapshot
kennt die neuen Steuerelemente nicht: Dort wirkt nur OIS (Vorgabe Still), der Blitz ist nur über `cam` auslösbar.

### 4.1 Abschnitte für die Abstimmungsdatei `s5kgn1.yaml`

Die Werte stammen aus Googles Abstimmung: **Diesen Abschnitt vor `abgleich.sh` prüfen**, die Datei selbst bleibt im
privaten Paket `oriole-camera-android`. Als neuer Algorithmus nach `GcamAe`:

```yaml
  - Flash:
      preCurrent: 125000
      mainCurrent: 700000
      torchCurrent: 57500
      target: 100
      flashGain: 4.5
      roiThreshold: 1.2
      roiWeight: 0.8
```

Unter `Af: pdaf:` das vorhandene `minConfidence: 0.8` auf 0.4 ändern (sonst kommen nur Werte ≥ 0,8 an) und ergänzen:

```yaml
        gaf:
          confidenceMin: 400
          confidenceMax: 600
          skipFineConfidence: 600
          weight: 0.7            # Android 0,45 je Bild; unsere Statistik kommt jedes zweite: 1 − 0,55²
          inFocus: 13
          trigger: 6
          triggerCount: 1
          stableRange: 20
          stableTime: 66
          maxNoMove: 5           # Android 10 Bilder
          fineStep: 4
          noiseGain: [ 1, 2, 4, 8, 16 ]
          noiseFactor: [ 1, 1.2, 1.3, 1.4, 1.5 ]
          dofPosition: [ 32, 55, 165, 270, 310 ]
          dofFactor: [ 1.6, 1.4, 1.1, 1, 1 ]
          rateSteps: [ 15, 16, 30, 70, 100, 200 ]
          rate: [ 1, 1, 0.7, 0.7, 0.8, 0.9 ]
          fineConfidence: [ 400, 700, 1000 ]
          fineFactor: [ 2, 1.5, 1 ]
```

## 5. Bisher geprüft (ohne Gerät)

| Prüfung | Ergebnis |
|---|---|
| Kernel arm64, LLVM=1, W=1 für beide Treiber; ganzer Baum mit Paket-Konfiguration; Gerätebäume oriole/raven/bluejay | keine Warnung aus den Änderungen |
| `checkpatch --strict` für beide Treiber | 0 Fehler, 0 Warnungen |
| OIS-Treiberfunktionen gegen eine Chip-Attrappe | Schreibfolgen wie §1.2, 65530 andere Adressen abgewiesen |
| LM3644-Treiberfunktionen gegen eine Attrappe | Registerfolgen, Grenzen, Rückkehr zur Taschenlampe richtig |
| libcamera (x86-64, `-Werror`), Testreihe | 49 bestanden, 0 fehlgeschlagen, 30 übersprungen (brauchen Geräte) |
| Blitzmessung mit simulierter Szene (12 Fälle, dazu Abbruch, fehlende Statistik, Blitz während der Messung) | Belichtung auf dem Sollwert oder an der Verstärkungsgrenze, LED am Ende immer aus |

**Nicht geprüft:** das Halten der Bilder im Pipeline-Handler (`holdForFlash`), jede echte Zeitlage, libcamera auf aarch64.

## 6. Prüfplan am Handy

Kernel als nächstes Paket bauen (r331) und zuerst **im RAM** starten, Rettungsmarke vorher:
`sudo touch /var/lib/oriole-test-boot; sync`, dann `FDE_TESTKEY=… scripts/ram-boot.sh 331`. Schritte 1–4 gehen mit der
installierten libcamera r54. Befehle als root, wenn nicht anders vermerkt. **Rückweg überall:** normaler Neustart in den
geflashten Kernel, danach das dazu passende Kernelpaket zurückspielen.

**1. Start und Kameras**

```sh
lsmod | grep -E 'lc898128|leds_lm3644|v4l2_flash'
dmesg | grep -iE 'lc898128|lm3644|csis'
su user -c 'cam -l'
media-ctl -p | grep -E 'entity.*(lc898128|lm3644)'
```

Erwartet: Module geladen, **drei Kameras**, beide Entitäten vorhanden. Harmlos: „Entity type … was not initialized!“ für
`lc898128`. Keine Kamera → Modul fehlt oder Probe gescheitert (`cat /sys/kernel/debug/devices_deferred`); nicht flashen.

**2. Taschenlampe wie bisher:** `echo 21 > /sys/class/leds/white:torch/brightness`, dann `echo 0 > …`; außerdem der
Schalter in Plasma. Erwartet: an und aus wie vorher.

**3. OIS** – das Gerät muss offen bleiben, sonst geht der Chip in Standby:

```sh
O=$(media-ctl -e 'lc898128 0-0024'); v4l2-ctl -d $O -L
exec 3<>$O
v4l2-ctl -d $O -c focus_position=1500 -c stabilization_mode=2; sleep 1
v4l2-ctl -d $O -c stabilization_mode=1; v4l2-ctl -d $O -c stabilization_mode=3
exec 3>&-
dmesg | tail
```

Erwartet: kein „not ready before …“, kein „write … failed“, kein „no stabilization“. Heißt der Knoten anders, Namen aus
Schritt 1 nehmen. **Keine Rohzugriffe per `/dev/i2c-0` auf 0x24**, auch nicht zum Nachsehen.

Wirkung: `cam` auf der Hauptkamera laufen lassen (mit r54 schaltet niemand sonst den Modus), das Gerät wie oben offen
halten, Handy frei in der Hand, je 60 Bilder mit Modus 1 (Off) und 2 (Still). Erwartet: Versatz zwischen den Bildern bei
Still deutlich kleiner, Bild ruhig, kein Brummen oder Zittern.
Abbruch bei Geräusch oder springendem Bild: `exec 3>&-`, Kamera schließen (Regler aus = Chip stromlos).

**4. Blitz über sysfs, kleinster Strom zuerst.** Handy auf eine Wand richten, nicht in die Augen:

```sh
cd /sys/class/leds/white:torch; cat max_flash_brightness max_flash_timeout   # 690950 160000
echo 40000 > flash_timeout; echo 10900 > flash_brightness; echo 1 > flash_strobe; sleep 0.5; cat flash_fault flash_strobe
```

Erwartet: kurzer schwacher Blitz, `flash_fault` = `flash-timeout-exceeded` (das normale Ende durch die Zeitgrenze) und
sonst nichts, `flash_strobe` 0, kein „Fehlermerker“ in `dmesg`. Dann `flash_brightness` 104700, 303000,
690950, zuletzt `flash_timeout` 160000, jeweils mit einigen Sekunden Pause. Danach muss Schritt 2 wieder gehen; leuchtet
die Taschenlampe vorher, muss sie nach dem Blitz weiterleuchten. Steht in `flash_fault` etwas anderes: nicht weiter erhöhen.

**5. libcamera aus dem Zweig** (Paket r55, vorher `~/kt/` mit r54 sichern), **noch ohne neue Abschnitte in der
Abstimmung:** alle drei Kameras in Snapshot, Autofokus nah/fern. Erwartet: wie bisher, dazu ruhigere Vorschau der
Hauptkamera; Meldung „Using stabilizer lc898128 …“. Rückweg: r54 aus `~/kt/`.

**6. Blitzfoto.** `/usr/share/libcamera/ipa/softisp/s5kgn1.yaml` nach `/etc/libcamera/ipa/softisp/` kopieren, dort
`Flash:` ergänzen. Skript `/tmp/blitz.yaml`:

```yaml
frames:
  - 40:
      AePrecaptureTrigger: 1
  - 100:
      FlashMode: 1
  - 101:
      FlashMode: 0
```

```sh
C=$(cam -l | grep -i s5kgn1 | cut -d: -f1)      # als user, Raum dunkel, Motiv in 1–2 m
LIBCAMERA_LOG_LEVELS=IPASoftFlash:DEBUG,SimplePipeline:DEBUG cam -c $C -s width=640,height=480,pixelformat=XRGB8888 \
  --capture=130 --metadata --script=/tmp/blitz.yaml --file=/tmp/b#.bin 2>&1 | tee /tmp/blitz.log | grep -E 'Metered|with flash|WARN|ERROR'
```

Erwartet: LED leuchtet ab Aufnahme 40 schwach und geht aus („Metered after N frames“, N < 50), bei Aufnahme 100 ein heller
Blitz, danach „Request 100 with flash in frame …“. Die Dateien tragen die Bildnummer des Sensors: Vor dem Blitzbild fehlen
sieben Nummern, es ist die erste Datei nach der Lücke (Nummer aus der Meldung). Dieses Bild ist ganz und gleichmäßig
beleuchtet, richtig belichtet, ohne dunklen Streifen; etwa sechs Bilder später sieht die Vorschau aus wie vor dem Blitz.
„Metering timed out“ → keine AE-Statistik. Dunkler Streifen oben/unten → `kLitFrames` bzw. `kExposureFrames` in `simple.cpp`
(`holdForFlash`). Zu hell/dunkel → erst den Wert „TET … -> …“ mit der Szene vergleichen. Danach `rm /tmp/b*.bin`,
Taschenlampe prüfen. Rückweg: Datei in `/etc/libcamera/…` löschen.

**7. gAF-Schwellen** – getrennt von Schritt 6: Abschnitt `gaf:` und `minConfidence: 0.4` in derselben Datei. Nah/fern
wechseln, ruhig halten, dunkler Raum. Erwartet: stellt mindestens so schnell scharf wie vorher (~0,4 s), pumpt nicht im
Stillstand. Rückweg: Abschnitt entfernen.

**8. Schlaf und Strom:** Kamera schließen, `an_aus` des SLG51000 (`/sys/bus/i2c/devices/*-0075/an_aus`) muss „aus“ zeigen;
dann `scripts/aufwach-loop.sh` und danach Schritt 1 und 2 noch einmal. Erwartet: deep wie bisher, Kameras danach da.

Erst nach 1–4 und 8 flashen; der alte Slot bleibt Rückweg.
