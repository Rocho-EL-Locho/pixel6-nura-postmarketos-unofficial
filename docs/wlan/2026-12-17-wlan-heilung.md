# WLAN startet nach einem Fehler selbst neu (2026-12-17)

Stürzt die Firmware des WLAN-Chips ab oder bricht seine PCIe-Verbindung weg, blieb das WLAN bisher tot, bis jemand den Treiber neu lud.
Ab Gerät r68 startet der Dienst `oriole-wlan-heilung` es neu wie Androids Framework.

**Stand:** gebaut und hier am Rechner gegen einen nachgebauten NetworkManager getestet (20 Tests). **Auf dem Handy noch nicht installiert.**

## Ursache

`bcmdhd` räumt nach einem Fehler nicht selbst auf. Es merkt sich nur, dass der Chip beim nächsten Einschalten stromlos gemacht werden
muss (`wl_accel_force_reg_on`), und meldet „HANG“ (nl80211-Vendor-Ereignis 0x001018/33). Auf diese Meldung hörte niemand. Der Kernel
braucht keine Änderung: „Schnittstelle herunter und wieder hoch“ reicht, damit der Treiber Link und Chip neu aufbaut.

## Wie Android es macht, und was der Dienst tut

Quellen: AOSP `packages/modules/Wifi` (`SelfRecovery`, `ActiveModeWarden`, `WifiLastResortWatchdog`, `ClientModeImpl`, `config.xml`) und
`hardware/broadcom/wlan` (`SetRestartHandler`, `SubSystemRestart`), Kopien in `quellen/aosp-wifi/` (Zweig `main`).

| Anlass | Android | hier |
|---|---|---|
| Treiber meldet HANG | WLAN aus, 2 s warten, WLAN an; ohne Obergrenze | genauso, über die Eigenschaft `Managed` in NetworkManager. Der WLAN-Schalter bleibt unberührt |
| WLAN startet nicht | höchstens zwei weitere Versuche je Stunde, dann aus | genauso, Meldung im Journal |
| Verbindungen scheitern dauerhaft | je 7 Fehlversuche bei **allen** bekannten Netzen in Reichweite, eines davon war schon einmal verbunden: Chip stromlos, WLAN neu | genauso, gezählt aus NetworkManagers Gerätezustand |
| danach | erst wieder nach einer gelungenen Verbindung, oder nach 2 h bei einem neuen Netz | genauso |
| zählt nicht | falsches Passwort, Netz nicht gefunden, Abbruch einer bestehenden Verbindung | genauso |

Bewusste Abweichungen:
- Android zählt Netze erst nach zehn Suchläufen ohne Treffer als weg, hier gilt die aktuelle Liste von NetworkManager.
- Lehnt ein überlasteter Access Point ab, zählt Android das nicht. NetworkManager nennt diesen Grund nicht, hier zählt es mit.
- Während des Neustarts (einige Sekunden) hält der Dienst eine Schlafsperre, unter Android erledigt das ein Wakelock.

## Prüfen am Handy

Über USB verbunden, WLAN an. Beide Proben benutzen Googles Testbefehle im Treiber: `probe` (`TEST_FORCE_HANG`) setzt nur die Meldung ab,
die Firmware läuft weiter. `absturz` (`MAKE_HANG`) lässt die Firmware wirklich abstürzen.

```
sudo apk add --simulate ./device-google-oriole-6-r68.apk ./device-google-oriole-zurueck-6-r68.apk   # nur diese zwei?
sudo systemctl daemon-reload; sudo systemctl start oriole-wlan-heilung
sudo /usr/lib/oriole/oriole-wlan-heilung probe      # danach dasselbe mit „absturz“
journalctl -fu oriole-wlan-heilung      # „WLAN neu starten“ … „WLAN läuft wieder“
```

Erwartet: nach etwa 10 s wieder verbunden, im Kernel-Protokoll `force_reg_on:1`. Danach einmal Tiefschlaf mit WLAN. Pakete: `stock/pakete-r68/`.

## Offen

- Abnahme am Handy wie oben.
- Ein Abbruch der PCIe-Verbindung lässt sich nicht gefahrlos nachstellen. Er führt im Treiber zur selben Meldung.
- RC-Seite wie Android (Zustand „Abbruch“, einfrierbare Warteschlange, IRQ-Leitung bei Link aus gesperrt):
  [Plan, Abschnitte 3.5 und 5.1](../vorarbeit/2026-11-24-pcie-restpunkte.md). Für die Heilung nicht nötig.

**Aus:** `systemctl disable --now oriole-wlan-heilung`. Quelle und Tests: `tools/wlan-heilung/`.
