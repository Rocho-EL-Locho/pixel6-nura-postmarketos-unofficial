# Telefonieren über Bluetooth (2026-12-17)

Gespräche laufen über ein verbundenes Headset oder die Freisprecheinrichtung im Auto: Ton in beide Richtungen, Annehmen, Auflegen und
Wählen am Gerät, Anrufanzeige, Lautstärke.

**Stand:** gebaut und hier am Rechner getestet (19 Tests mit nachgebautem Modem, BlueZ und Headset). **Auf dem Handy noch nicht
installiert, noch kein Ton gehört.** Kernel r321, `modem-google-oriole` r11, `klang-google-oriole` r3, Pakete in `stock/pakete-bt/`.

## So macht es Android

Der Ton läuft nicht über den Hauptprozessor, sondern Modem ↔ AoC ↔ Bluetooth-Chip.

| Schritt | Inhalt | Quelle |
|---|---|---|
| Sprachverbindung | „Enhanced Setup Synchronous Connection“ mit Datenweg **PCM (1)** statt HCI (0). mSBC oder CVSD wandelt der Bluetooth-Chip | `esco_parameters.cc`; die Stock-Einstellungen schalten keinen anderen Weg ein |
| Warten | 160 ms | `adev_set_parameters` (`BT_SCO=on`), `audio.primary.gs101.so` |
| AoC | `BT_RX`/`BT_TX` mit 8 oder 16 kHz, S16, ein Kanal. `BT Mode` = `SCO` (8 kHz) oder `ESCO` (16 kHz) | `audio_bt_aoc.so`: `refine_setting`, `apply_setting`, `update_bt_mode` |
| Wege | `BT_RX Mixer EP5`, `EP4 TX Mixer BT_TX`, Mikrofonquelle `BT_MIC` | `mixer_paths.xml`: `voice-callP bt`, `voice-callC bt-mic`, `bt-mic` |
| Sprachmodul | eigene Abstimmung aus `BLUETOOTH.dat`, ein Mikrofon. Kennung 68, oder 67, wenn das Headset Geräusche selbst unterdrückt | `audio_fortemedia_aoc.so`: `remap_to_fvsam_dev`, `fm_device_id_to_mic_num` |
| Lautstärke | regelt das Headset (0 bis 15), das Sprachmodul steht auf höchster Stufe | `AudioService` für die 15 Stufen |

Dekompilat: `quellen/bt-rea/`, AOSP-Quellen: `quellen/aosp-bt/`.

## Was bei uns fehlte

1. **Kernel:** Linux kann den Datenweg PCM, aber `hci_bcm` bot ihn nicht an. Patch 0217, wenige Zeilen, wie bei Qualcomm-Chips.
   Der AoC-Treiber war schon vollständig.
2. **Freisprechprofil:** PulseAudio meldet es an, kennt aber keine Anrufe. Das übernimmt jetzt `oriole-headset` nach Androids Ablauf
   (`bta_ag_cmd.cc`, `bta_ag_sco.cc`) und spricht mit dem Modemdienst. PulseAudio gibt das Profil ab (`oriole-headset.pa`), Musik
   bleibt dort.
3. **Umschalten:** `oriole-gespraech` kennt den dritten Ausgang.

## Verhalten

- Ist ein Headset verbunden, beginnt das Gespräch am Handy und wandert ins Headset, sobald die Sprachverbindung steht. Klappt sie
  nicht, bleibt es am Handy.
- Lautsprecherknopf: an = Handy-Lautsprecher, aus = zurück ins Headset.
- Taste am Headset legt den Ton aufs Handy und holt ihn zurück. Fällt das Headset aus, geht es am Handy weiter.
- Der Bildschirm bleibt an, der Näherungssensor läuft nur am Hörer.

## Anders als Android

- Kein LC3 („Super-Breitband“): kann der Bluetooth-Teil des Kernels nicht. 16 kHz gehen.
- Kein Klingelton aus dem Handy ins Headset, das Headset klingelt selbst. Kein Makeln, keine Sprachsteuerung.
- Öffnet ein altes Headset die Sprachverbindung von sich aus, wird sie abgelehnt.
- Das Mikrofon des Headsets steht Apps (Sprachnachricht, Internettelefonie) nicht zur Verfügung. Bisher bot PulseAudio das an,
  getestet war es nie.

## Prüfen am Handy

Reihenfolge, jeweils erst weiter, wenn der Schritt stimmt:

1. Kernel r321 im RAM starten (`scripts/ram-boot.sh 321`), dann Klang r3 und Modem r11 nach Trockenlauf installieren.
2. `journalctl -u oriole-headset`: „Freisprechprofil angemeldet“. Musik über Bluetooth geht noch.
3. Headset verbinden: „Headset verbunden“. Es geht auch ohne eigenes Headset: Ein Rechner kann die Freisprecheinrichtung spielen.
4. **Ohne Anruf:** `sudo python3 headset-probe.py` (`tools/modem/`): Ton ins Headset, Aufnahme vom Headset. Das klärt die eine offene
   Frage, ob zwischen AoC und Bluetooth-Chip Ton fließt.
5. Testanruf mit Zustimmung des Nutzers: beide Richtungen, Tasten am Headset, Lautsprecherknopf, Auflegen am Headset.
6. Tiefschlaf mit verbundenem Headset.

**Vermutung, die Schritt 4 klärt:** Die Firmware des Bluetooth-Chips stellt seine PCM-Leitungen von selbst richtig ein. Androids
Treiber schickt dafür nichts, und auch im Gerätebaum steht dazu nichts.

**Aus:** `systemctl disable --now oriole-headset`. Soll PulseAudio das Profil wieder bekommen, `/etc/pulse/default.pa.d/oriole-headset.pa`
löschen und neu anmelden. Quelle und Tests: `tools/modem/oriole-headset`, `test_oriole_headset.py`.
