# Lyric-Abstimmung dekodieren (Kamera, ISP-Spike 2026-10-20)

Eigene Werkzeuge, um die protobuf-Abstimmungsdateien der Pixel-Kamera-HAL („Lyric“, APEX
`com.google.pixel.camera.hal.apex`) zu lesen. Die Daten selbst sind Google-proprietär und liegen nur unter
`stock/kamera-tuning/` (Baurechner), nicht im Repo.

- `extract_fdp.py` – FileDescriptorProto-Blöcke aus HAL-Bibliotheken (z. B. `liblyric_hwl.so`) schneiden.
- `filter_fds.py`, `fds2proto.py` – daraus ein sauberes FileDescriptorSet bzw. lesbares Schema bauen.
- `carve.py` – eingebettete `.binarypb`-Blobs aus Bibliotheken (z. B. `libg3a.so`) herausschneiden.
- `pbdec.py` – Dekoder mit Schema:
  `python3 -I tools/lyric-tuning/pbdec.py stock/kamera-tuning/desc/clean.fds .apcamera.TuningUsecaseData <datei.binarypb> [max]`

Kamera K.5a (Abstimmung für libcamera, Ledger `docs/kamera/2026-10-24-k5a-ledger.md`):
- `pbtext.py` – Textausgabe von `pbdec.py` in verschachtelte Python-Daten lesen (ohne Argument-Schema: Feldpfade zählen).
- `k5a_auszug.py` – Farbmatrizen, Graupunkte und AWB-Gewichte kompakt ausgeben.
- `k5a_lsc.py` – Vignettierungstabellen (LSC) als JSON herausziehen.
- `k5a_yaml.py` – daraus `imx355.yaml` für den Software-ISP erzeugen (`stock/kamera-tuning/k5a/`).

Alle Eingaben als Daten behandeln (`python3 -I`, nie etwas aus den entpackten Abbildern ausführen).
Ergebnisse und Befunde: `docs/kamera/2026-10-20-isp-spike-hal.md`.
