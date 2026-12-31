# Gesten wie bei Android (#16) und ein App-Satz für Telefon, Nachrichten, Kontakte, Termine (#40)

Stand 2026-12-31. Zweimal Einschalttaste am Handy bestanden; Umdrehen beim Klingeln, App-Satz und Abgleich nur am PC geprüft. `oriole-plasma` 1.4.0, `oriole-sensors` 1.1.1.

## Gesten im Vergleich

| Android (Pixel 6) | Plasma Mobile 6.8.4 auf unserem Handy |
|---|---|
| Hochwischen: nach Hause; mit Halten: App-Übersicht der offenen Apps; am unteren Rand seitlich: letzte App | da |
| Zurück vom Rand | da (eigenes Repo) |
| Von oben: Benachrichtigungen und Schnelleinstellungen | da |
| Zweimal Einschalttaste: Kamera | **neu** (`oriole-gestures`) |
| Klingelndes Handy umdrehen: stumm | **neu**, der Beschleunigungssensor läuft nur beim Klingeln |
| Lautstärketaste beim Klingeln: stumm | ging nur mit GNOME Calls, **neu** auch mit Plasmas Telefon-App |
| Doppeltippen weckt | gibt es, bei uns aus: Das Touch-Panel müsste dafür im Schlaf laufen |
| Hochheben weckt | fehlt; der Sensorchip kann es (`device pickup`), müsste Linux aber wecken |
| Bildschirmfoto mit Einschalt- und Leiser-Taste | nur über die Schnelleinstellungen |
| Assistent aus der Ecke, Einhandmodus | fehlt, nicht geplant |

War das Handy schon gesperrt, öffnet sich die Kamera erst nach dem Entsperren. Android hat dafür eine eigene Ansicht ohne Zugriff auf die Fotos,
Plasma Camera nicht. War es entsperrt, geht sie seit `powerdevil` r103 direkt auf: Der erste Druck schaltet den Bildschirm aus, gesperrt wird erst 400 ms nach dem
Loslassen, und der zweite Druck verwirft die ausstehende Sperre (`keepUnlocked()`, wie `CAMERA_GESTURE_PREVENT_LOCK` in Android).

## Ein App-Satz

Vorgabe ist Plasmas Satz: Telefon, Spacebar, Telefonbuch, Calindori, Uhr. Die ersten drei lesen denselben Kontaktordner, und von den Kalendern weckt nur
Calindori das Handy. **Umgestellt wird erst auf Befehl**, für den eigenen Benutzer, Phosh bleibt unberührt:

```
oriole-apps status
oriole-apps plasma --dry-run
oriole-apps plasma          # kopiert Chattys Nachrichten zu Spacebar und blendet die GNOME-Apps in Plasma aus
oriole-apps undo
```

Geprüft mit den echten Datenbanken von Chatty 0.8.9 und Spacebar 6.8.4. Nichts wird doppelt kopiert, vorher entsteht eine Sicherung, Chatty behält alles.
Anhänge und Gruppen kommen nicht mit. `oriole-modem` schützt SMS jetzt auch bei Spacebar vor Verlust.

## Kontakte und Termine vom Server

```
oriole-dav setup https://… BENUTZER      # fragt nach dem Passwort, am besten ein eigenes nur fürs Handy
oriole-dav status
oriole-dav off
```

Stündlich, solange das Handy wach ist; es weckt nie. Bei Widerspruch gewinnt der Server, wie bei Android. Gegen einen Radicale-Server geprüft: beide
Richtungen, Änderung auf beiden Seiten, Löschen, falsches Passwort. Sind auf einer Seite plötzlich alle Einträge weg, wird nichts gelöscht.

## Prüfung am Handy

- [ ] `oriole-apps plasma`, ab- und anmelden: SMS kommt in Spacebar an, alte Nachrichten sind da, Anruf klingelt genau einmal
- [x] (2026-12-31) Einschalttaste zweimal schnell (mit `powerdevil` r103): entsperrt und hell → Kamera direkt, ohne Sperrbildschirm; dunkel und gesperrt → erst entsperren
- [x] (2026-12-31) Sicherheit: ein Druck sperrt; zweimal langsam (eine halbe Sekunde Abstand) sperrt; nach dem Doppeldruck sperrt der nächste einzelne Druck wieder
- [ ] Klingeln lassen und umdrehen (mit Ton, nach Absprache): still, der Anruf läuft weiter
- [ ] `oriole-dav setup` mit einem Testadressbuch, danach ein Anruf von einem Kontakt daraus: Name erscheint
- [ ] Termin in 15 Minuten in Calindori, Bildschirm aus: Erinnerung kommt aus dem Tiefschlaf
- [ ] Schlafstrom nach einer Nacht unverändert

Vorausgesetzt werden `spacebar`, `plasma-dialer`, `plasma-phonebook`, `calindori`, `kclock`, `py3-phonenumbers`, `vdirsyncer`. Rückweg: `oriole-apps undo`,
`oriole-dav off`, `systemctl --user mask --now oriole-gestures`.
