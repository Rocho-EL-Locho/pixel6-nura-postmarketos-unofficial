# Plasma Mobile im Container, ohne Handy

Startet KWin und plasmashell der Alpine-Fassung ohne Bildschirm, mit nachgebildeten Berührungen und Tasten und echten Bildschirmfotos (393 × 873, wie das Handy bei
2,75-facher Skalierung). Damit entstanden am 2026-12-29/30 die Korrekturen zu #39 (verlorene Wische), #16 (Gesten) und #8 (Android-Apps).

    docker build -t plasma-mobil tools/plasma-container
    docker run -d --name pm --device /dev/dri/renderD129 plasma-mobil        # Baurechner; sonst ein anderes aus /dev/dri/renderD*
    sleep 15
    docker exec pm bash -c '. /root/env.sh; /root/touch "w 0 196 700 196 200"; sleep 1; python3 /root/bild.py /root/b.png' && docker cp pm:/root/b.png .
    docker rm -f pm

`touch` nimmt Schritte nacheinander: `d ID x y` auflegen, `m ID x y` bewegen, `u ID` abheben, `c` abbrechen, `w ID x1 y1 x2 y2` schneller Wisch (0,2 s),
`W …` langsamer Wisch (0,9 s), `k CODE -CODE …` Tasten nach Linux-Nummern drücken und loslassen, `sMS` warten.

Ein Grafikgerät ist nötig: Ohne `--device`, auch mit `LIBGL_ALWAYS_SOFTWARE=1` oder `KWIN_COMPOSE=Q`, stürzt KWin 6.8.4 beim Bildschirmfoto ab (geprüft 2026-12-30).

Eigene Fassung eines Pakets prüfen: das x86_64-Paket oder die gebauten Dateien in den Container kopieren, `plasmashell` beenden, neu starten.

Grenzen: x86_64 statt ARM, andere Grafik, kein Schlaf, keine Sensoren, kein Telefon. Eine nachgebildete Berührung ist kein Finger. Das Ergebnis ersetzt die Prüfung am
Handy nicht, aber ein hier nachgestellter Fehler ist in Minuten statt Stunden eingegrenzt.

Android-Apps darin starten: `docker exec pm apk add android-translation-layer@testing`, die APK hineinkopieren, dann
`docker exec pm bash -c '. /root/env.sh; android-translation-layer -w 390 -h 780 /root/app.apk'`. Was einer App fehlt, zeigt `tools/atl/fehlende-funktionen.py`.
