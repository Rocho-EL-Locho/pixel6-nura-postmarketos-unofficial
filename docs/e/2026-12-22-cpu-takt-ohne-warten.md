# CPU-Takt wechseln, ohne auf die Firmware zu warten

Gefunden beim Messen von Firefox mit der Video-Ebene (5f): Die GPU war aus, der Verbrauch sank trotzdem kaum.

**Stand 2026-12-22 07:00:** Gewinn gemessen auf r939 (nur RAM). Die erste Fassung hat das Handy im Dauertest aufgehängt; die
Korrektur ist geschrieben (r940) und am Gerät **noch nicht geprüft**.

## Ursache

- Bei einem Video wechselt der Taktregler (`schedutil`) den Takt des kleinen und des großen Clusters je etwa 400-mal in der
  Sekunde.
- Unser ACPM-Takttreiber schickte je Wechsel zwei Nachrichten (neuer Takt, dann Rückfrage) und wartete auf beide in einer
  `udelay`-Schleife: 0,43 und 0,55 ms je Wechsel. Die Threads `sugov:0` und `sugov:6` belegten damit 19 und 23 % eines Kerns.
- Android wartet bei MIF, INT und den drei CPU-Clustern nicht (`config.response = false` in `exynos_acpm_set_rate()`,
  `quellen/soc-gs/drivers/soc/google/cal-if/acpm_dvfs.c`) und nimmt den angeforderten Takt als den aktuellen.

## Messung (r939, ein Start, Schalter zur Laufzeit umgelegt)

Summe der PMIC-Kanäle, Firefox mit 1080p-Video im Vollbild auf der Video-Ebene, drei Runden im Wechsel:

| Variante | Firefox-Video | Lastspitzen (`burst.py`) |
|---|---|---|
| warten wie bisher (`clk_acpm.nowait=0`) | 1488 / 1322 / 1295 mW | 685 / 677 mW |
| **nicht warten** (`nowait=1`) | **950 / 953 / 1083 mW** | **617 / 612 mW** |
| nicht warten + Androids Grenze fürs Heruntertakten | 1274 / 1437 / 1235 mW | 655 / 631 mW |

- Firefox im Mittel 995 statt 1368 mW, also 27 % weniger; Lastspitzen 10 % weniger. Die Reaktionszeit war überall gleich
  (Median 8,6 ms).
- **Bewusste Abweichung von Android:** Dessen Regler `sched_pixel` taktet erst nach 5 ms (klein) bzw. 20 ms (mittel, groß)
  herunter. Bei uns kostet das Strom und bringt nichts Messbares, darum nicht übernommen.

## Absturz im Dauertest und Korrektur

`tools/cputakt/taktprobe.py` stellt auf allen Clustern zufällige Takte ein und vergleicht sie mit der Buchführung der
Firmware und den echten PLLs.

| Lauf (r939) | Wechsel | falsche Takte | Ergebnis |
|---|---|---|---|
| `nowait=0`, ohne Pausen | 6214 (1700/s) | 0 | gut |
| `nowait=1`, mit 20 ms Pausen | 3613 (834/s) | 0 | gut |
| `nowait=1`, ohne Pausen | – | – | **Handy hängt, startet neu** |

Wahrscheinliche Ursache, aus der dekompilierten ACPM-Firmware (`FUN_00007c84`): Ist die Antwortschlange voll, schreibt sie
„qfull“ ins Protokoll und bleibt **für immer** in einer Warteschleife. Der Kernel ließ nur einen Platz frei; solange jeder auf
seine Antwort wartete, fiel das nicht auf. Vom Absturz selbst gibt es kein Protokoll.

Nachgestellt am Rechner (`tools/acpm-sim/`): die Sendefunktionen des Treibers unverändert übersetzt, fünf Threads gegen eine
nachgebildete Firmware, die bei „qfull“ stehen bleibt; Schlangenlänge 3, 4, 8, 16 und 32:

| Fassung | nicht warten | warten |
|---|---|---|
| r939 | steht bei **jeder** Länge, nach 37 bis 153 Wechseln | gut ab Länge 8, steht bei 3 und 4 |
| r940 | gut, rund 19 500 Wechsel je Sekunde, höchstens 7 Antworten in der Schlange | gut |

Alle Rückfragen lieferten den zuletzt gewünschten Takt, auch beim Umschalten zur Laufzeit und mit langsamer Firmware; die
Prüfer von GCC für Wettläufe und Speicherfehler fanden im Treiber nichts. Die Länge der echten Schlange ist nicht bekannt.

Korrektur in `exynos-acpm.c` (Zweig `acpm-nowait` von linux-gs101, `4d6933917`): Reihenfolge und zwei freie Plätze wie
Androids `__acpm_ipc_send_data()`, dazu je Takt höchstens eine offene Anfrage. Der zweite Wechsel desselben Takts schläft, bis
der erste fertig ist.

## Offen

1. r940 (gebaut) im RAM: `taktprobe.py` mit `nowait` 0 und 1, ohne Pausen und mit Zusatzlast. Hängt es wieder, war „qfull“ nicht die
   Ursache; nächster Verdacht ist ein Cluster, der stromlos wird, während sein Takt noch wechselt.
2. Danach Tiefschlaf, CPU-Leerlauf (SICD), Kerne aus/an, Temperaturregelung, Videocodec, Kamera, Funk.
3. Firefox und Lastspitzen mit r940 neu messen.

Notschalter: `echo 0 > /sys/module/clk_acpm/parameters/nowait`, dauerhaft `clk_acpm.nowait=0`.
