# Nebenprojekt Bedienung wie Android – Zurück-Geste (Plasma Mobile)

Stand 2026-12-14 22:05. Ziel des Nutzers: Bedienung so leicht wie Android; erster Punkt: **Wischen vom linken oder
rechten Rand zur Mitte = ein Schritt zurück.** Grundlage ist Plasma Mobile 6.8.4 (Nutzerentscheid 2026-12-14,
zusätzlich zu Phosh installiert, Sitzungswahl in phrog).

## Aufbau (Entwurf 1, von Hand installiert, noch nicht im Gerätepaket)
- **KWin-Skript** `oriole-zurueck` (`tools/zurueck/kwin/`, auf dem Handy `~/.local/share/kwin/scripts/oriole-zurueck`,
  `kwinrc` `[Plugins] oriole-zurueckEnabled=true`): `registerTouchScreenEdge(KWin.ElectricLeft/Right, …)` – KWin
  nimmt den Randwisch selbst ab, die App sieht ihn nicht; ruft `org.oriole.Zurueck.Zurueck()` auf.
- **Nutzerdienst** `oriole-zurueck` (`/usr/lib/oriole/oriole-zurueck`, `systemd --user`, Python + py3-evdev + Gio):
  virtuelles Eingabegerät „oriole-zurueck“, sendet `KEY_BACK` (XF86Back), dazu feedbackd `button-pressed`.
- **udev** `/etc/udev/rules.d/70-oriole-uinput.rules`: `/dev/uinput` mit `uaccess` für den Nutzer am Sitz.
- Geprüft: D-Bus-Aufruf → `KEY_BACK` an `event3` (evtest). Offen: Wisch am Gerät durch den Nutzer, Verhalten je App
  (Firefox, Kirigami-Apps, libadwaita-Apps), Rückmeldung beim Ziehen (Pfeil wie Android), Aufnahme ins Gerätepaket.

## Abschalten
`systemctl --user disable --now oriole-zurueck`; Skript: `kwriteconfig6 --file kwinrc --group Plugins --key
oriole-zurueckEnabled false` und `qdbus6 org.kde.KWin /KWin reconfigure`.
