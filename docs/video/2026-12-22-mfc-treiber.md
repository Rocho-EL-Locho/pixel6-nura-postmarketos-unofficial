# Videocodec MFC: eigener Treiber (Decoder und Encoder), 2026-12-21/22

**Stand 2026-12-22:** Decoder und Encoder laufen am Handy (r330 im RAM-Start mit neuem Gerätebaum, Module von
Hand geladen) und sind geprüft, siehe „Ergebnisse am Handy“. Noch in keinem Kernelpaket.

Zweig `mfc` in linux-gs101 (Arbeitsbaum `~/Projekte/oriole/.wt/linux-mfc`, nicht gepusht): MIF-Quelle, Decoder,
Gerätebaum, Encoder (je ein Commit).

## Hardware (aus Androids Kernelquellen)

- MFC v14.2.1, Register 0x1C8D0000, Interrupt SPI 568, zwei SysMMU (0x1C870000/0x1C8A0000), Domäne
  `pd_mfc`, Takt über ACPM (`GS101_CLK_ACPM_DVFS_MFC`), Stufen wie Android 134–664 MHz.
- Eine Firmware (`mfc_fw.bin` aus Googles Vendor-Abbild, privat) läuft auf einem eigenen Kern. Sie
  liegt fest an Adresse 0x10000000, alle Puffer darüber.
- Kann H.264, HEVC, VP9, VP8, MPEG-2, MPEG-4, H.263; 10 Bit bei HEVC und VP9. AV1 macht ein anderer
  Block (BigOcean), der hier nicht vorkommt.

## Warum nicht `s5p-mfc` aus Mainline

Der kennt bis v12 nur den alten Ablauf mit festen Bildpuffern. Die gs101-Firmware bekommt mit jedem
Bild einen Zielpuffer und meldet, welche sie noch als Referenz braucht („dynamic DPB“). Androids
Treiber ist etwa 60 000 Zeilen groß (zwei Kerne, NAL-Warteschlange, DRM, Statistik); übernommen sind
Register, Startablauf, Takttabelle und Fehlerbehandlung, der Rest ist neu und klein (~2500 Zeilen).

## Bewusste Abweichungen von Android

- **Größe des Eingabepuffers** (`CPB_SIZE`): Android rechnet nur den Rest hinter dem Offset, wir ab
  der Pufferadresse (wie `s5p-mfc`). Sonst reicht das Fenster bei langem SEI vor dem ersten Bild nicht.
- **Reine Kopf-Puffer** gibt der Treiber sofort zurück (wie `s5p-mfc`); GStreamer wartet sonst bei
  MPEG-2 ewig.
- **Leerlauf:** nach 1 s ohne Bild sichert die Firmware ihren Zustand und die Domäne geht aus.
  Android macht das nur beim Systemschlaf.
- VP9 mit Größenwechsel ohne Schlüsselbild: Neustart beim nächsten Schlüsselbild.

## Prüfung in der VM (`tools/mfc-sim/`)

x86-Kernel mit KASAN, Lockdep und kmemleak, „Firmware“ mit libavcodec, Vergleich Bild für Bild mit
Software-Dekodierung:

| Prüfung | Ergebnis |
|---|---|
| `v4l2-compliance` mit Datenstrom | 54/54, 2 Hinweise (kein `CREATE_BUFS`) |
| ffmpeg: H.264 (3 Dateien), HEVC, VP9, VP8, MPEG-2 | bitgleich |
| GStreamer: dieselben, dazu HEVC 10 Bit | bitgleich |
| VP9 10 Bit | 60/60 Bilder; Prüfsumme nur nach Umrechnung verglichen, daher nicht bitgenau belegt |
| Größenwechsel 320×240 → 640×368 → 176×144 → 320×240 | bitgleich (GStreamer, ffmpeg) |
| je 30 Sprünge in H.264, HEVC, VP9 | gut |
| Pause (Sleep/Wakeup), Schlaf beim Dekodieren | bitgleich |
| 4 Streams + 3 abgebrochene gleichzeitig, 3 Runden; Modul neu laden | bitgleich, keine Lecks |
| Firmware antwortet nicht / Ausnahme | Client bekommt Fehler, nächster Lauf geht |

Gefunden und behoben: die ersten drei Punkte unter „Abweichungen“ bzw. unten – Eingabefenster,
Kopf-Puffer, fehlende `CROP`-Ziele bei `S_SELECTION` (ffmpeg zeigte 856 statt 854 Spalten), HEVC als
Vorgabe-Codec (GStreamer sah sonst kein P010).

Nicht prüfbar ohne Handy: ob die echte Firmware startet und dieselben Werte erwartet, Zugriff über die
SysMMU (S2MPU-Zustand), Tempo, Strom.

## Ergebnisse am Handy (2026-12-22, r330)

### Decoder

| Prüfung | Ergebnis |
|---|---|
| `v4l2-compliance` ohne / mit Datenstrom | 48/48, 54/54, je 2 Hinweise (kein `CREATE_BUFS`) |
| H.264, HEVC, VP8, VP9, HEVC 10 Bit, VP9 10 Bit; 1080p60; 4K60 H.264 und HEVC | bitgleich mit Software |
| MPEG-2 | höchstens 2 Stufen Abweichung, ~73 dB (Rundung der IDCT, von der Norm erlaubt) |
| Größenwechsel, 60 Sprünge, beschädigte Ströme, `kill -9`, Tiefschlaf beim Dekodieren | gut, keine SysMMU-Fehler |
| Tempo (Bilder/s) | 1080p: H.264 171, VP9 167; 4K: HEVC 98, HEVC 10 Bit 77, H.264 75 |
| 1080p60 H.264 (Summe der PMIC-Bucks, Bildschirm an) | Leerlauf 1460 mW, MFC 1532 mW, Software 2488 mW |
| 4K60 HEVC (eigene Messreihe) | Leerlauf 1633 mW, MFC 1976 mW, Software 4984 mW |

Nicht geprüft: MPEG-4, H.263, Prüfsumme von HEVC 10 Bit in 4K60 (nur angesehen).

Am Gerät gefunden und behoben: Absturz bei MPEG-2 (Codec-Puffer der Größe 0).

### Encoder (H.264, HEVC, VP8, VP9)

Startwerte aus Android: `2026-12-22-encoder-vorgaben-rea.md`.

| Prüfung | Ergebnis |
|---|---|
| `v4l2-compliance` mit Datenstrom | 54/54, keine Hinweise |
| NV12, NV21, YU12, YV12, RGBX, BGRX, P010; Quelle per DMA-BUF | 34–38 dB bei 20 Mbit/s, Ränder sauber |
| 1–2 B-Bilder, VBR/CBR/CQ, Schlüsselbild auf Wunsch, GOP und Bitrate im Lauf, Drain, Neustart, Ausschnitt | gut |
| Größen 32×32 (HEVC/VP9 64×64) bis 4096×4096, 2160×3840 | gut |
| vier Codecs gleichzeitig, Encoder neben Decoder, `kill -9` | gut |
| Zielpuffer zu klein (4K-Rauschen, CQ 100) | nur dieses Bild fehlt, der Rest bleibt dekodierbar |
| Tiefschlaf beim Kodieren | Datei gleich |
| Tempo (Bilder/s) H.264/HEVC/VP8/VP9 | 1080p 173/179/154/174, 4K 64/79/64/76 |
| Aufnahme 1080p30 | Leerquelle 661 mW, MFC 773 mW, x264 ultrafast 1091 mW |

Am Gerät gefunden und behoben: Nach dem Drain nimmt die Firmware nichts mehr an (Instanz neu öffnen); HEVC und VP9
unter 64 Bildpunkten abgelehnt; Ausschnitt muss auf 16 ausgerichtet sein; getrennter Kopf (`HEADER_MODE_SEPARATE`)
entfernt, weil FFmpeg ihn als eigenes Bild in die Datei schreibt; `NAL_ABORT` ohne auf „bereit“ zu warten (wie Android).

- Bei HEVC 10 Bit setzt die Firmware `pps_cb/cr_qp_offset` −12 wie unter Android: Farben genauer, Helligkeit ~2 dB schlechter.
- GStreamer wählt bei H.264 ohne Vorgabe das Profil Baseline; `video/x-h264,profile=high` angeben.
- FFmpeg kann über V4L2 keine B-Bilder kodieren.

Offen: Aufnahme mit den Kamera-Apps.

### Messfallen

- `videoconvert` dithert von sich aus: für Prüfsummen `dither=none chroma-mode=none matrix-mode=none`.
- `fakesink` lässt GStreamer jedes Bild kopieren (90 statt 170 Bilder/s): `fakevideosink` nehmen.
- ffmpegs `psnr`-Filter rechnet Farben um, wenn nur eine Seite als bt709 markiert ist (22 statt 35 dB): rohes YUV vergleichen.

## Anwendungen

- **GStreamer** (Showtime, Snapshot): nimmt `v4l2h264dec` usw. von selbst.
- **FFmpeg, Firefox, mpv:** FFmpegs `*_v4l2m2m`-Decoder geben nur kopierte Bilder aus, Firefox verlangt
  `AV_PIX_FMT_DRM_PRIME`. Dafür der Paket-Fork `ffmpeg` (pmaports-oriole, `forks/ffmpeg`).
