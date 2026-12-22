# ebene-test – Prüfprogramm für die Video-Ebene (Phase 5f)

Legt ohne KWin RGB- und NV12-Bilder auf die beiden Ebenen von `gs101-drm` und vergleicht die Prüfsumme (CRC), die der DECON über jedes gesendete Bild bildet. Niemand muss auf den Bildschirm schauen: gleiche CRC heißt gleiches Bild. Farben misst es, indem es das einfarbige RGB-Bild mit derselben CRC sucht.

Ablauf am Handy, erwartete Werte und Abbruchkriterien: `docs/phase5/2026-12-22-5f-geraetetests.md`.

## Bauen

Nur Kernel-Schnittstellen, keine Bibliothek außer `libm`. Statisch gebaut läuft es auch unter Alpine (musl), auf dem Handy muss nichts installiert werden:

```sh
aarch64-linux-gnu-gcc -O2 -Wall -static -o /tmp/ebene/ebene-test tools/video-ebene/ebene-test.c -lm
```

Auf einem Alpine-Rechner stattdessen `gcc -O2 -Wall -static -o ebene-test ebene-test.c -lm` mit `gcc musl-dev linux-headers`.

## Aufruf

Als root, mit gestopptem KWin (`systemctl stop greetd`): `ebene-test [--hz 60|90] [--heap system] [--ohne-farbkette] TEST[=N] …`. Ohne Angaben zeigt es alle Tests. Rückgabe 0 = alles in Ordnung, 1 = mindestens ein `FEHLER`, 2 = nicht gelaufen.

Das Programm vergleicht vor und nach jedem Test die Fehlerzähler aus debugfs (`dpp1`, `decon`, `ebenen`) und meldet jeden Anstieg als `FEHLER`.

## Was geprüft ist

In einer VM gegen ein umgebautes `vkms` (CRC auf 8 Bit gerundet, Farbkette aus Fixed Matrix und 1D LUT) laufen `info`, `crc`, `nv12`, `drehen`, `farben`, `lut`, `flips`, `anaus`, `ruhe` und `halten` ohne Fehler. `fenster`, `muster` und `takte` brauchen `gs101-drm`, der Skalierer ebenso (`vkms` kann nicht skalieren). Ob der Treiber alle Szenen bei 60 Hz annimmt, ist mit seinen eigenen Prüf- und Taktfunktionen nachgerechnet.
