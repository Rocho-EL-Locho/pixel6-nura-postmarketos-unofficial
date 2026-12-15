# Sensoren am AoC (E.4) – Schritt 1: Protokoll und Werkzeug

Stand 2026-12-15, nur am Rechner gearbeitet. **Am Handy ist noch nichts ausprobiert.**
Grundlage und Stufenplan: [Vorarbeit vom 24.11.](../vorarbeit/2026-11-24-usf-registry-sensoren.md). Wo sich beide
widersprechen, gilt dieses Dokument.

## Ergebnis

- **Protokoll vollständig** für alles, was wir brauchen: Registry laden, Sensorliste, Sensor starten und stoppen, Messwerte.
  Belegt aus `libusf.so`, die neben dem Client auch den Server-Code der Firmware enthält, mit Gegenprobe im Maschinencode
  der Firmware (gleiche Sprungtabelle der Anfragen).
- **Werkzeug fertig:** `tools/usf/usf.py` (nur Python, keine Fremdpakete).
- **Geprüft gegen Googles eigenen Server:** Der USF-Server aus `libusf.so` läuft unter `qemu-aarch64` auf dem Rechner. 19
  Prüfungen bestehen: Die Anfrage nach einem Server und die Zerlegung großer Nachrichten sind Byte für Byte gleich wie
  bei Googles Client, und Googles Registry enthält nach `laden` genau die Werte aus dem oriole-Skript.
- **Der Touch ist beim ersten Versuch nicht gefährdet**, solange `/dev/ftm5` und `/tbn` fehlen (Abschnitt 2).
- **Nicht geprüft:** echte Sensoren und Messwerte. Die Bibliothek bringt keine Sensoren mit; die Befehle `sensoren` und
  `messen` sind nur gegen einen selbst geschriebenen Ersatz getestet.

## 1. Berichtigungen zur Vorarbeit

| Vorarbeit | Richtig |
|---|---|
| Registry in Stufe 0 zeilenweise per `usf_reg_edit set` | Nur als ganzes Skript (Anfrage 0x18). Der Skriptleser legt einen neuen Knoten erst an, wenn alle seine Werte gelesen sind; zeilenweise gäbe es den Knoten vor seinen Werten |
| Passende `.reg`-Datei selbst auswählen | Der AoC wertet die Filterzeilen aus. Das HAL schickt alle Dateien samt Gerätekennung, unpassende werden übergangen |
| `StartSamplingReq` mit 15 Feldern, Feld 5 = Wecken | 17 Felder, Feld 5 = **nicht** wecken |
| Meldemodus ohne Werte | 1 fortlaufend, 2 bei Änderung, 3 einmalig; 0 lehnt der AoC ab |
| Anmeldung am Ereignis-Kanal evtl. nötig | Nur für Direktkanäle (gemeinsamer Speicher), nicht für normale Messwerte |
| Ob `sensor_test` in der Konsole existiert, offen | Steht in derselben Befehlstabelle wie `usf_reg_edit`, das am Gerät läuft |
| UUID `8bb8…c541` unklar | Zeitserver |
| Unterste 16 Bit im Messwert-Kopf = Sensor | Sensor-**Typ**, nicht die Nummer |

## 2. Touch: was der AoC ohne `/dev/ftm5` und `/tbn` tut

- **Geräte:** Nach „Registry geladen“ fragt der AoC jeden eingebauten Treiber nach seinem Registry-Pfad (`FUN_78041fda`).
  Fehlt der Knoten, legt er kein Gerät an; sonst eines je Unterknoten. Ohne `/dev/ftm5` wird `spi0` nie geöffnet.
- **Bus-Übergabe:** Fehlt `/tbn`, kehrt die Einrichtung sofort zurück (`FUN_7806c198`). Erst mit `tbn_mode=1` öffnet der AoC
  die Leitungen `gpio39`/`gpio90` und meldet den Interrupt an.
- `usf.py laden` lässt beide Knoten weg und setzt `/vsc single_tap_enable=0`, `long_press_enable=0`. Das ist eine bewusste
  Abweichung von Android, bis die Bus-Übergabe (TBN) im Kernel portiert ist (Stufe 4).

## 3. Nachrichten

Alles sind FlatBuffers. Texte sind Bytevektoren **mit** abschließender Null. Eine Nachricht hat höchstens **1012 Byte**
(`EfwTransportClient`, 0x3f4), größere werden zerlegt.

| Schicht | Felder |
|---|---|
| Hülle | 0 Art (1 Anfrage, 2 Antwort, 3 Fragment, 4 Stapel, 5 Ereignis, 9 Messwerte), 1 Inhalt |
| Anfrage | 0 Kennung, 1 laufende Nummer, 2 Server-Nummer, 3 Daten |
| Antwort | 0 Kennung, 1 laufende Nummer, 2 Fehler (0 = gut), 3 Daten |
| Fragment | 0 fest 1, 1 Gesamtgröße, 2 Ort, 3 Daten; nur lückenlos und der Reihe nach |
| Stapel | 0 Vektor von Tabellen, darin 0 = eine vollständige Nachricht |

| Kennung | Anfrage | Daten | Antwort |
|---|---|---|---|
| 1 | Echo | 0 Bytes | 0 Bytes |
| 3 | Server suchen (an Nummer 1) | 0 UUID | 0 Nummer |
| 5 | Sensorliste | – | 0 Vektor von Nummern |
| 4 | Sensor-Info (an den Sensor) | – | siehe unten |
| 8 | Sensor starten | siehe unten | 0 Abo-Nummer |
| 9 | Sensor stoppen | 0 Abo-Nummer | – |
| 10 | neu einstellen | 0 Abo, 1 Periode, 2 Latenz, 3 passiv, 4 „passiv“ übernehmen | – |
| 0x0b / 0x19 | Zeit abgleichen / lesen | 0, 1 Zeiten in ns / – | – / 0 Zeit |
| 0x0e | Puffer leeren (alle Abos dieses Kunden am Sensor) | 0 Kennung für die Fertigmeldung | – |
| 0x15 | Registry lesen | 0 Pfad | 0 Werte (je 0 Name, 1 Wert), 1 Unterknoten (je 0 Name) |
| 0x16 | Registry setzen | 0 Pfad, 1 Werte | – |
| 0x17 | Registry löschen | 0 Pfad, 1 Name | – |
| 0x18 | Skript laden | 0 Text, 1 CDT, 2 MLB | – |
| 0x1b | Registry als Skript | 0 Pfad | 0 Text |

Server: Registry `d76a14cc…82c0`, Sensoren `6b31cbf0…fc4d`, Zeit `8bb81b18…c541`.

**Sensor-Info:** 0 Name, 1 Typ, 2 Auflösung (float), 3 kleinste Periode ns, 4/5 FIFO-Größe, 6 größte Periode ns, 7 Hersteller,
8 Ratenumrechnung möglich, 9 Messbereich (float), 10 Registry-Pfad, 11 laufende Nummer je Typ, 12 kleinste Periode ohne
Begrenzung, 13 versteckt (Android zeigt ihn nicht).

**Sensor starten:** 0 Modus, 1 Periode ns, 2 Latenz ns, 3 Ratenumrechnung (`src`), 4 passiv, 5 nicht wecken, 6 Ereignis-Kanal
(0 = dieser), 7 und 8 nur für Direktkanäle (Kennung, Android-Typ), 9 Aufbereitung (−1 roh, 0 Werk, 1 Umgebung, 2 Laufzeit, 3 alles = Vorgabe), 10 Kunde,
11 Zeitstempel in Android-Zeit, 12 stromsparender Speicher, 13 `include_bias`, 14 Periode nicht begrenzen. Bedeutung
von 15 und 16 offen; Android lässt sie auf der Vorgabe (1 und 0).

Wie Android setzt `usf.py` bei fortlaufenden Sensoren `src`, wenn der Sensor es kann. „Nicht wecken“ wählt zugleich den
Kanal `…usf.non_wake_up`.

**Messwerte (Art 9, kein FlatBuffer):** `u32` Format (1), `u32` Kunde, `u32` Abo, `u32` Kopf = Breite << 26 | Anzahl << 16 | Typ;
je Messwert `u64` (Bits 0–59 Zeit in ns, 60–63 Genauigkeit) und Breite × `float`. Androids HAL übernimmt die Zahlen
unverändert, sie sind also schon in Android-Einheiten (m/s², rad/s, µT, hPa, Lux). Genauigkeit: 0 = hoch, 1 = unbrauchbar,
2 = niedrig, 3 = mittel.

**Gerätekennung:** CDT = `product << 16 | stage << 12 | major << 8 | minor << 4 | variant` aus `/chosen/plat/*` (je 4 Byte, höchstes
zuerst); MLB = Zahl hinter „MLB“ in `/chosen/config/pcbcfg`.

**Ablauf beim HAL:** Server suchen, Skripte laden (`/vendor/etc/sensors/registry`, darin `append`, dann `persist`, dann
`/data/…`), `/ loaded=1`, Zeit abgleichen, Sensorliste. Steht `loaded` schon, lädt Android nicht noch einmal.

Typnummern und Meldemodus je Typ stehen in `tools/usf/usf.py` (`TYPEN`, `BEI_AENDERUNG_TYPEN`, `EINMALIG_TYPEN`), abgeschrieben
aus Androids HAL.

## 4. Werkzeuge

| Datei | Zweck |
|---|---|
| `tools/usf/usf.py` | Registry prüfen, laden, lesen; Sensoren auflisten; messen. Aufruf: `usf.py --help` |
| `tools/usf/flach.py` | FlatBuffers schreiben und lesen |
| `tools/usf/test_usf.py` | Prüfungen; ohne Googles Server laufen 10 von 19 |
| `tools/usf/abgleich/abgleich.sh` | alle Prüfungen gegen Googles Server unter `qemu-aarch64` |
| `tools/aoc-fw-rea/usf-vorbereiten.sh` | füllt `quellen/usf-rea/` aus dem Stock-Abbild, mit `rea` samt Ghidra-Lauf |
| `tools/aoc-fw-rea/zeig.py`, `fw.py`, `such.py`, `reltab.py` | im Dekompilat von Bibliothek und Firmware nachschlagen |

Für spätere REA an der Firmware: Der Code läuft an `0x7800d000`, nicht an `0x9800d000`. `mkelf.py` ist berichtigt; Ghidra
erkennt damit 7249 statt 4505 Funktionen.

## 5. Schritt 2: erster Versuch am Handy (mit dem Nutzer)

Alles wirkt nur im Arbeitsspeicher des AoC. Ein Neustart stellt den alten Zustand her.

1. **Nur lesen, am Kabel:**
   - `usf.py` und `flach.py` sowie `quellen/usf-rea/registry/sensors/registry/` nach `/var/tmp/usf/` kopieren.
   - `sudo python3 usf.py pruefen registry` → genau ein oriole-Skript passt (erwartet `oriole_dvt.reg`).
   - `persist` sichern: `sudo dd if=/dev/disk/by-partlabel/persist of=/var/tmp/persist.img bs=1M`, nach `stock/persist/`
     holen. Dann nur lesend einhängen (`mount -o ro,noload`) und `sensors/registry/` herauskopieren (Werkskalibrierung).
2. **Vorbereiten:** `sudo systemctl disable oriole-aoc-registry.service`, neu starten, Kabel stecken lassen. Danach
   `sudo modprobe -a aoc_channel_dev aoc_char_dev aoc_control_dev`.
3. **Laden:** `sudo python3 usf.py stand` (erwartet: nicht geladen), dann
   `sudo python3 usf.py laden registry registry/append persist-registry --fertig`.
4. **Messen:** `sudo python3 usf.py sensoren`, dann `sudo python3 usf.py messen accelerometer`. Flach auf dem Tisch
   sollte eine Achse etwa 9,8 zeigen. Danach Licht und Näherung.
5. **Prüfen:** Touch, Ton, WLAN in Ordnung? Danach deep: schaltet MIF im Schlaf noch ab, wie hoch ist der Strom
   (`tools/odpm/odpm.py`, Schienen L6S und L7S)?
6. **Zurück:** `sudo systemctl enable oriole-aoc-registry.service`, neu starten.

**Abbrechen bei:** Touch-Ausfall, Neustart oder Absturz des AoC, MIF bleibt im Schlaf an.
