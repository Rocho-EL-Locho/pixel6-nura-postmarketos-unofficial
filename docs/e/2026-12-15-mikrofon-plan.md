# Mikrofon (E.2b) – Stand und Plan

Stand 2026-12-15 15:35. Ziel: Aufnahme über die eingebauten Mikrofone wie Android (Pegel, Aufbereitung im AoC-DSP),
nutzbar für Programme über PulseAudio.

## Befunde
- **Rohaufnahme läuft:** Route `EP1 TX Mixer INTERNAL_MIC_TX = 1` (Androids Pfad `audio-recordC`, `mixer_paths.xml`),
  dann PCM 8 (EP1 capture, S16/S24/S32, 1–4 Kanäle, 8–96 kHz) – ohne Route scheitert das Öffnen mit EINVAL.
  Sprachprobe (48 kHz, mono, 16 bit): Grundrauschen RMS ≈ 7, Sprache bis RMS 235/Spitze 971 (≈ −30 dBFS), ≈ 30 dB Abstand;
  vom Nutzer über den Lautsprecher (20-fach verstärkt, über PulseAudio) gehört. Voreinstellung der Karte:
  `BUILDIN MIC ID CAPTURE LIST` = 0,-1,-1,-1, `Audio Capture Mic Source` = Builtin_MIC, `MIC Record Soft Gain (dB)` = 0.
- **Mikrofon-Versorgung:** L20M_DMICS ist always-on (Android-DT ebenso), die Treibermeldung „unsupported dmic power list,
  err = -22“ ist harmlos (Android-DT hat für gs101 auch keine `dmic_power_list`).
- **Androids Konfiguration** (Stock-Vendor `etc/audio_platform_configuration.xml`, `mixer_paths.xml`): Normale Aufnahme
  `UC_AUDIO_RECORD` = PCM 8, Perioden 20 ms × 4. Eingangsfälle mit Tuning-IDs: Handy-Mikrofon 62/63/64 (1/2/3 Mikrofone),
  Camcorder 70–75; Mikrofone builtin_mic_1 (unten), builtin_mic_2 (hinten), builtin_mic_3 (oben).
- **HAL** (`audio.platform.aoc.so`, Ghidra-Dekompilat auf zweitrechner `/mnt/daten/pixel6/rea-mic/aus/`):
  `get_capture_cfg`/`get_single_capture_cfg` sammeln je Eingangsgerät eine Backend-Konfiguration; die Aufbereitung
  schickt `aoc_send_tuning` über **`/dev/acd-audio_input_tuning`** (Daten aus `/vendor/etc/aoc/` – `recording.gatf`,
  `HANDSET.dat`, `HANDSFREE.dat`, `HEADSET.dat`, `BLUETOOTH.dat`, `mcps.dat`; `AocTuning::loadTuningFile`,
  `generateCaptureSubmode`, `searchTuningData`). Die Mikrofon-ID-Liste setzt der HAL nicht selbst.
- **Nebenbefund Ton nach dem Start:** `oriole-audio` prüfte `…/19000000.aoc/firmware` unmittelbar nach `modprobe`,
  der AoC-Treiber war 50 ms später fertig → Firmware nie geladen, keine Karte, PulseAudio ohne Ausgang. Direkte
  Wiedergabe über `hw:0,0` erreicht den Lautsprecher nicht, nur über PulseAudio (wie in E.2).

## Plan
1. **Gerät r49:** `oriole-audio` wartet bis 10 s auf den AoC-Treiber; Mikrofon-Quelle in PulseAudio auf PCM 8.
2. **Route nur während der Aufnahme** (wie die Wiedergabe ab r217): prüfen, ob `EP1 TX Mixer INTERNAL_MIC_TX` sofort
   bindet und Strom kostet; falls ja, im Treiber erst beim Start des Aufnahme-Streams binden.
3. **REA Tuning:** Format von `recording.gatf`/`*.dat`, Schlüssel (`generateTuningKey`, Submode Aufnahme), Kopf und
   Ablauf auf `/dev/acd-audio_input_tuning`; danach ein Dienst, der beim Aufnahmestart Androids Tuning 62 sendet.
4. Abnahme: Pegel und Klang gegen eine Android-Aufnahme (gleiche Stelle, gleicher Abstand).

## Nachtrag 15:45 – Schritte 1/2 erledigt (Gerät r49), Tuning-Weg im HAL
- **Gerät r49** (pmaports-Patch 0266): `oriole-audio` wartet bis 10 s auf `…/19000000.aoc/firmware`, setzt
  `EP1 TX Mixer INTERNAL_MIC_TX = 1`; PulseAudio-Profil `google-oriole-aoc.conf` (udev `PULSE_PROFILE_SET`):
  Sink `lautsprecher` (PCM 0), Quelle `mikrofon` (PCM 8, Standard), 48 kHz (`daemon.conf.d/90-oriole-48k.conf`).
  Neustart: Karte kommt von selbst. **Route kostet nichts:** Setzen schickt keinen AoC-Befehl (`aoc_path_put` nur
  Auswahl); beim Öffnen von PCM 8 folgen `mic_input_source`, `[input] 0x00d0`, Trigger `0x0125`, beim Schließen
  `0x00eb`, `be_shutdown INTERNAL_MIC_TX`, `0x00d1` – kein Kernel-Umbau wie bei der Wiedergabe (r217) nötig.
- **Tuning (REA `audio.platform.aoc.so`):**
  - Dateien: `/vendor/etc/aoc/recording.gatf` (Googles Format, RIFF-artig: `tunc`, `vern`, `tung`, `etag` …) für
    Aufnahme/Wiedergabe; `HANDSET/HANDSFREE/HEADSET/BLUETOOTH.dat` („FV_SAM“, Fortemedia-Sprachmodul, Telefonie).
  - `AocTuning::generateTuningKey`: Eingang (`usecase+8 == 0`, nur TX) → `0x3000000000000000 | (tuning_id & 0x3fff) << 46`
    (Ausgang 0x2…, Telefonie 0x1…); `generateCaptureSubmode` = 0. Normale Aufnahme Handy-Mikrofon: tuning_id 62.
  - `aoc_send_tuning` → `getAocTuningData(key)` → `aoc_tuning_set_bulk_offline_modules(ctrl, handle, block_ids[4], 4,
    data, len, flag)`; Block-IDs je Schnittstelle aus der Tabelle `DAT_0011e0c4` (je 0x88 Byte), für die Aufnahme laut
    Konfiguration `BE_HW_TX_INTF_0` = 134, 128, 137. Kanal: `/dev/acd-audio_input_tuning` (Ausgang
    `/dev/acd-audio_output_tuning`, Massendaten `acd-audio_input_bulk_tx/rx`).
  - Offen: `.gatf`-Blockformat (`parseSingleFile`, `searchTuningData`) und Kopf/Ablauf auf dem Tuning-Kanal
    (`init_aoc_tuning_ctrl`, `__aoc_tuning_set_bulk_data`, „control header“).
