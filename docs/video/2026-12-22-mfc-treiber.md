# Videocodec MFC: eigener Treiber (Decoder), 2026-12-21/22

**Stand:** Decoder geschrieben und in einer virtuellen Maschine gegen eine nachgebildete Firmware
geprüft. **Am Handy lief er noch nicht** (Handy seit 2026-12-21 22:07 nicht startbar,
`docs/2026-12-21-slot-merker-rettung.md`).

Zweig `mfc` in linux-gs101 (Arbeitsbaum `~/Projekte/oriole/.wt/linux-mfc`, nicht gepusht):
`97a3a32f2` MIF-Quelle, `2f387d57b` Treiber, `21c3cb3c2` Gerätebaum.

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

ffmpeg kennt P010 im `v4l2m2m`-Dekoder nicht (Fehler „Internal bug“): 10 Bit dort nur per Software.

## Prüfplan am Handy

1. RAM-Start von Kernel mit Zweig `mfc` (bzw. Module `~/nacht/mfc/mod` auf r330 **nur** mit dem neuen
   Gerätebaum), Firmware nach `/lib/firmware/mfc/gs101-mfc.bin`.
2. `v4l2-compliance` ohne Datenstrom; dann ein Bild H.264, dmesg auf SysMMU-Fehler ansehen.
3. Prüfsummen wie in der VM, dann 1080p60 und 4K.
4. Leerlauf: Domäne `mfc` nach 1 s aus, deep unverändert.
5. CPU-Last und Strom gegen Software-Dekodierung.
