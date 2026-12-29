# Internet- und Videoanrufe (#43)

Stand 2026-12-29. Vorbereitet am PC, **am Handy noch nichts gemessen.**

## Wichtigster Fund: Ton und Schlaf

`oriole-suspend` fragt nur logind nach Sperren. Programme, die Musik spielen oder einen Internetanruf halten, melden das PowerDevil, und das behält es für sich (im
Quelltext von 6.8.4 nachgelesen). Bei dunklem Bildschirm und ohne Kabel schläft das Handy danach spätestens nach 60 s ein, mitten in Musik, Podcast oder Anruf.
Android hält das System wach, solange sein Tonmischer läuft.

Korrektur in `oriole-system`, Zweig `sound-awake`: wach, solange ein Tongerät spielt oder aufnimmt (`/proc/asound/…/status`) oder ein Bluetooth-Tonstrom läuft. Eine
Pause zählt nicht, PulseAudio schließt das Gerät 5 s nach dem letzten Ton. Schalter `AWAKE_WITH_SOUND=no` in `/etc/oriole-suspend.conf`. **Preis:** jeder Benachrichtigungston
hält das Handy rund 5 s länger wach; ob sich das in der Nacht bemerkbar macht, muss die Messung zeigen.

Aus dem Quelltext geschlossen, nicht am Handy gesehen. Gegenprobe mit dem alten Stand: Musik starten, Kabel ab, Bildschirm aus, 90 s warten.

## Firefox ESR 153

| Punkt | Voreinstellung | Bei uns |
|---|---|---|
| Kameras über PipeWire | aus | an, schon durch `mobile-config-firefox` 5.5.2 |
| Hardware-Encoder für Anrufe | aus (auf Android an) | an, neu in `oriole-video.js` (`media.webrtc.encoder_creation_strategy=1`, `media.webrtc.hw.h264.enabled`) |
| Echounterdrückung, Rauschen, Pegel | an | unverändert |

## Selbsttest

`tools/anruftest/anruftest.py` auf dem Handy als normaler Benutzer starten, `http://localhost:8765/` in Firefox öffnen. Es geht nichts ins Netz, Aufnahmen verlassen den
Browser nicht. Der Bericht liegt danach als `~/anruftest-….json` im Home.

| Knopf | Was er misst | Ton? |
|---|---|---|
| Alles kurz (3 min) | alle Kameras (Startzeit, Bildrate, aufrecht?), ein Videoanruf im Browser mit Front- und Rückkamera, ob der Videocodec im Chip benutzt wird | nein |
| Nur Echo | Rauschen im Sprachtakt über den Lautsprecher, einmal mit und einmal ohne Echounterdrückung | **ja, laut** |
| Bildschirm aus | ob der Anruf bei dunklem Bildschirm weiterläuft | nein |
| 20 Minuten | Bildrate, Temperatur und Strom alle 10 s | nein |

Durchgelaufen in Firefox ESR 153 mit Scheinkamera und Scheinmikrofon.

## Ziel und offene Punkte

- Ziel aus dem Issue: 20 Minuten mit Front- und Rückkamera, Gegenseite hört sich nicht selbst, nicht wärmer als beim Filmen. Als Richtwert für das Echo: 20 dB Dämpfung oder
  höchstens 3 dB über der Stille (eigene Setzung, nicht von Android).
- Hörmuschel und Bildschirm am Ohr gibt es bei Internetanrufen nicht, `oriole-ear` kennt nur Mobilfunkanrufe. Erst entscheiden, wenn die Messung da ist.
- Ein echter Anruf mit einer zweiten Person bleibt nötig (Verzögerung, gleichzeitiges Sprechen, eingehender Mobilfunkanruf).
