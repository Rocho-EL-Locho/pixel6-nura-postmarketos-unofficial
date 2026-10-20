# Lyric-Abstimmung dekodieren (Kamera, ISP-Spike 2026-10-20)

Eigene Werkzeuge, um die protobuf-Abstimmungsdateien der Pixel-Kamera-HAL („Lyric“, APEX
`com.google.pixel.camera.hal.apex`) zu lesen. Die Daten selbst sind Google-proprietär und liegen nur unter
`stock/kamera-tuning/` (Baurechner), nicht im Repo.

- `extract_fdp.py` – FileDescriptorProto-Blöcke aus HAL-Bibliotheken (z. B. `liblyric_hwl.so`) schneiden.
- `filter_fds.py`, `fds2proto.py` – daraus ein sauberes FileDescriptorSet bzw. lesbares Schema bauen.
- `carve.py` – eingebettete `.binarypb`-Blobs aus Bibliotheken (z. B. `libg3a.so`) herausschneiden.
- `pbdec.py` – Dekoder mit Schema:
  `python3 -I tools/lyric-tuning/pbdec.py stock/kamera-tuning/desc/clean.fds .apcamera.TuningUsecaseData <datei.binarypb> [max]`

Alle Eingaben als Daten behandeln (`python3 -I`, nie etwas aus den entpackten Abbildern ausführen).
Ergebnisse und Befunde: `docs/kamera/2026-10-20-isp-spike-hal.md`.
