# SIT: So spricht Android mit dem Modem

Stand 2026-12-16. Quelle: `libsitril.so`, `vendor.radio.protocol.sit.{base,stream}.so` und `rfsd` aus der Stock-Firmware, mit
Ghidra zerlegt (Ergebnisse in `quellen/ril-rea/`, nicht im Repo). Nachgebaut in `tools/modem/sit.py`, am Gerät geprüft.

Android benutzt für Telefonie, SMS und Daten nicht den AT-Kanal, sondern das Protokoll SIT auf `/dev/umts_ipc0` (zweite SIM:
`umts_ipc1`). Ein Lese- oder Schreibvorgang ist eine Nachricht.

## Aufbau (little endian)

| Versatz | Feld | Bemerkung |
|---|---|---|
| 0 | u8 Art | 0 Anfrage, 1 Antwort, 2 Meldung |
| 2 | u16 Nummer | z. B. 0x603 |
| 4 | u16 Länge | gesamte Nachricht |
| 6 | u32 Kennzahl | nur Anfrage und Antwort |
| 10 | u8 Fehler | nur Antwort, 0 = in Ordnung |
| 12 | Daten | bei Meldungen ab 8 |

## Benutzte Nachrichten

| Nummer | Zweck | Daten (Versatz in der ganzen Nachricht) |
|---|---|---|
| 0x0200 | SIM-Zustand | – |
| 0x0603 | Anmelde-APN setzen, Länge 0xFB | 12 cid = 1, 13 Funkart = 14 (LTE), 14 Datenprofil, 15 APN-Art, 16 APN, 117 Benutzer, 167 Kennwort, 217 Anmeldeverfahren (3 = PAP/CHAP), 218 IP-Art (3 = v4 und v6), 219 P-CSCF, 248 IP-Art beim Roaming |
| 0x0700 / 0x0701 | Anmeldestand Sprache / Daten | Antwort: 12 Stand, 13 Ablehnungsgrund, 14 bzw. 15 Funkart |
| 0x0710 | Daten erlauben | 12: 1 = ja |
| 0x0800 / 0x0801 | Funk schalten / abfragen | 12 u32: 2 = an, 1 = aus |
| 0x0802 | Meldung: Funkzustand | u32 |
| 0x0949 | Uhrzeit setzen | Jahr − 1900, Monat ab 0, Tag, Stunde, Minute, Sekunde |
| 0x4600 | Betreiberpaket setzen, Länge 0x214 | 12 u32 Länge, 16 Ordner, 0x110 u32 Länge, 0x114 SHA-1 des Manifests |
| 0x4601 | Meldung: Betreiberpaket | 0 = nicht übernommen, 1 = übernommen (beobachtet) |
| 0x4602 | Meldung: SIM gelesen, welches Paket? | ICCID, IMSI, Länge der Netzkennung (0x41), Anbietername (0x42), GID … |

## Betreiberpaket

`/vendor/firmware/carrierconfig/` enthält je Netzbetreiber Einstellungen fürs Modem. `cfg.db` ordnet der SIM ein Paket zu, für
die Telekom `de_dtag`. Nach 0x4600 liest das Modem die Dateien selbst über `rfsd` und legt die Werte in `nv_normal.bin` ab.

Vorher meldete `AT+GOOGCONFPACK?` „Blobs are not loaded“. Diese Abfrage zeigt das auch nach dem Laden noch an, sie taugt also
nicht als Nachweis. Maßgeblich ist 0x4601 mit Wert 1.
