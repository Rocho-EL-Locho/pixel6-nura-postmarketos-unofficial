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
