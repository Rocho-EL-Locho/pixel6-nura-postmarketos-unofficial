# Startbildschirm reagiert nicht aufs Wischen (#39)

Stand 2026-12-29. Mit dem echten Plasma Mobile 6.8.4 kopflos am PC nachgestellt und korrigiert. **Am Handy bestanden (Nutzer, 2026-12-31).**

## Befund

| Nr. | Was passiert | Ursache | Heute | Mit Korrektur |
|---|---|---|---|---|
| 1 | **Kein Wisch geht mehr**, Tippen, langes Drücken und die obere Leiste gehen. Nur ein Neustart von `plasmashell` hilft | Bearbeiten-Modus → „Widgets“ → nach Hause: Die Widget-Liste wird unsichtbar, bleibt aber aktiv, und solange sie aktiv ist, sperrt `SettingsComponent.homeScreenInteractive` das Wischen | tot | geht |
| 2 | Schneller Wisch nach unten schließt die App-Übersicht nicht, schneller Wisch nach rechts blättert falsch | Die Richtung kommt aus der letzten Bewegung. Fasst Qt einen schnellen Wisch zu einer Bewegung zusammen, ist die letzte immer null | verloren | geht |
| 3 | Schneller, leicht schräger Wisch nach oben öffnet nichts | Ab 10 Punkten seitlich gilt ein Wisch als seitlich, auch wenn er 170 Punkte nach oben geht | verloren | geht |
| 4 | Wisch genau schräg nach rechts oben wird nie erkannt | Die Entfernung wird als Unterschied zweier Summen gerechnet, die sich dabei aufheben | verloren | geht |
| 5 | Nach einer abgebrochenen Berührung (Bildschirm aus, Geste) wird das nächste Antippen verschluckt; die Übersicht bleibt halb offen | Der Abbruch setzt nichts zurück | verschluckt | geht |
| 6 | Zweiter Finger löst einen Wisch aus | Es zählt immer der erste Punkt | falsch | geht |

**Passt das zum 2026-12-21?** Nr. 1 erklärt das Fehlerbild von damals (alle Wische tot, Rest geht, Neustart hilft). Dagegen spricht: Damals half auch
„Bearbeiten-Modus öffnen und schließen“ nicht, und dabei hätte die Widget-Liste sichtbar sein müssen. Ob es genau dieser Weg war, ist also nicht bewiesen.
Nr. 2, 3 und 5 passen zu „manchmal geht der Touch nicht“.

Widerlegt: hängender Finger in Qt (das Zwei-Finger-Tippen hätte ihn gelöst), falsche Ansicht (der Bearbeiten-Modus setzt sie zurück), abgebrochenes
Ziehen eines Widgets (nachgestellt, heilt von selbst).

## Korrektur

Fork `plasma-mobile` 6.8.4-r102 in pmaports-oriole, Zweig `plasma-fixes` (Forgejo):
- `1001` KDEs eigene Änderung f156027d vom 2026-12-03 (behebt Nr. 6), nicht in 6.8
- `1002` Nr. 4 und 5, dazu: ein ruhender Finger sperrt die anderen nicht mehr
- `1003` Nr. 1 bis 3

Paket gebaut (aarch64), Dateien und Abhängigkeiten wie Alpines r2.

## So wurde geprüft

- Wischfläche allein: 11 Fälle mit QtTest und Qt 6.12.1. Heutige Fassung: 6 scheitern, mit KDEs Änderung allein 5, mit dem Fork keiner.
- Ganze Oberfläche: Container mit Alpine edge, `kwin_wayland --virtual` in Handygröße (393×873), Berührungen über KWins `fake-input`. Eine kleine
  Bibliothek in `plasmashell` gibt den Zustand der Wischflächen aus. Ohne Grafikgerät (`/dev/dri/renderD…`) stimmt der Bildtakt nicht, und Qt hält Bewegungen zurück.

## Prüfung am Handy

1. `apk add --simulate` für das Paket, dann einspielen und ab- und anmelden.
2. Hoch, runter, seitlich wischen, langsam und schnell, auch schräg mit dem Daumen.
3. Lange drücken → „Widgets“ → Home-Geste → hochwischen: Die App-Übersicht muss aufgehen.
4. Mitten im Hochwischen die Einschalttaste drücken, wieder einschalten, ein Symbol antippen: Es startet beim ersten Mal.

Danach kann das Berührungsprotokoll weg (`~/.config/systemd/user/plasma-plasmashell.service.d/90-touch-diagnose.conf`). **Rückweg:** Alpines Paket,
`apk add plasma-mobile=6.8.4-r2`.

## Nebenbei

- `powerdevil` r102: Die Energieseite zeigte „Energiesparen“, wenn gar kein Profil gewählt war, und man konnte es dann nicht auswählen. Jetzt steht dort das aktive.
- `plasma-nm` r101: Der Hotspot-Dialog sagt, was am Passwort fehlt, und der Hotspot lässt sich auch bei ausgeschaltetem WLAN einschalten; danach geht das
  WLAN wieder aus. Letzteres ist auch am PC ungeprüft (braucht ein echtes WLAN-Gerät).
