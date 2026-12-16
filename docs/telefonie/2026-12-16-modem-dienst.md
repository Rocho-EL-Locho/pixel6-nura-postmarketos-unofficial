# Modem im Alltag: Dienst mit der Schnittstelle von ModemManager (M.4)

Stand 2026-12-16, Paket `modem-google-oriole` r3, Kernel r313. Das Modem startet mit dem Handy: 48 Sekunden nach dem
Einschalten ist es im Telekom-Netz und online.

## Was geht

| Funktion | Über |
|---|---|
| Netz, Empfang, Netzname in der Oberfläche | `org.freedesktop.ModemManager1` |
| Mobiles Internet (IPv4 und IPv6), Wechsel mit dem WLAN in beide Richtungen | NetworkManager, Profil „Telekom Mobilfunk“ |
| SMS empfangen und senden, Zustellbericht, mehrteilig, Emoji | „Unterhaltungen“ (Chatty) |
| Funk aus und an, Netzart (2G, 4G, beides) | Schalter „Mobile Daten“ bzw. `mmcli` |

SMS gehen auch über LTE (Test 20:52). Die frühere Vermutung „nur über 2G“ war falsch.

## Aufbau

- `oriole-modem-firmware.service`: lädt `cpif`, legt frische Kopien der Modemdaten an und startet Androids `cbd` und `rfsd`
  in der abgeschotteten Umgebung. Was das Modem in die Kopien schreibt, gilt nur bis zum nächsten Start.
- `oriole-modem.service` (`tools/modem/oriole-modem`): spricht SIT mit dem Modem und bietet die D-Bus-Schnittstelle von
  ModemManager an. Dessen eigener Dienst ist durch das Paket maskiert.
- `/etc/nftables.d/02_rmnet.nft`: sperrt alles, was über Mobilfunk von außen kommt.
- Paketquellen: `scripts/export-modem.sh`. Test ohne Handy: `MODEM_XML=… dbus-run-session -- python3
  tools/modem/test_oriole_modem.py` (nachgebildetes Modem, Gegenprobe mit `mmcli`).

## Wo SMS liegen

`/var/lib/modem/sms`, bis „Unterhaltungen“ sie abholt. Danach 30 Tage in `archiv/` darunter, nur für root lesbar.
Zurückholen: Datei nach `/var/lib/modem/sms` verschieben, `systemctl restart oriole-modem`.

Am 2026-12-16 ging so eine SMS in der App verloren: Eine erste Instanz von Chatty holte sie ab und wurde 20 Sekunden später
beendet. Verschwindet die App innerhalb von 60 Sekunden nach dem Abholen, bietet der Dienst die SMS jetzt erneut an.

## Abschalten

`systemctl disable --now oriole-modem oriole-modem-firmware` (Funk und Modem aus) oder `pcie_gs101.modem=0` auf der
Kernel-Zeile. Paket entfernen stellt ModemManager wieder her.

## Stolperfallen

- Fehlt in der Umgebung ein Hilfsprogramm aus toybox, scheitert `cbd` still am Replay-Archiv, und das Modem meldet „SIM not
  inserted“. Deshalb enthält das Paket alle Namen (`tools/modem/paket-toybox.txt`).
- Die Datenverbindung muss denselben APN haben wie die Anmeldung, sonst lehnt das Modem mit Grund 2253 ab.
- NetworkManager verlangt für IPv6 ein Gateway; der Dienst nennt `fe80::1`.

## Offen

- **Anrufe** (VoLTE über IMS, Ton über den AoC)
- **Schlaf:** Der Dienst schaltet unwichtige Meldungen des Modems vor dem Schlaf ab, das Handy schlief danach 46 und 58
  Sekunden am Stück (geweckt vom WLAN). Verbrauch über eine Nacht mit Funk ist noch nicht gemessen.
- NetworkManager trennt mobile Daten vor jedem Schlaf. Push-Nachrichten kommen unterwegs also erst nach dem Aufwachen.
- MMS: `mmsd` findet für den APN `internet.telekom` keine MMS-Angaben in der Anbieterliste.
- SIM mit PIN, Netzwahl von Hand, 5G, Roaming: nicht umgesetzt bzw. nicht getestet.
