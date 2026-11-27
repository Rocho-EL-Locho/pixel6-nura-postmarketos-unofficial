# Wachzeit nach Display aus und nach Hintergrund-Wecken (S.2.3)

Stand 2026-11-27. Gerätepaket r38 (Dienst `oriole-einschlafen`), Kernel r273.

## Ausgangslage

- Die SoC-Grundlast im Wachzustand bei Display aus liegt bei ~117 mA am Akku (s2idle ebenso), deep bei 14 mA.
  Die großen Posten (IO-Schienen L3M/L4M und ihre Speiser) verschwinden nur in SLEEP; das ist wie unter Android
  (`2026-11-25-odpm-wach-zerlegung.md`, Nachtrag 2026-11-27).
- Jede Sekunde wach kostet damit ~103 mA mehr als deep, also ~0,029 mAh.
- Bis Gerät r37 wartete der Einschlafdienst fest **20 s nach jedem Hintergrund-Wecken** und **60 s nach Display aus**
  (gewählt in S.1c, 2026-10-17, ohne Android-Bezug). Ein Wecken kostete damit ~0,5 mAh; zehn Weckungen je Stunde
  ergeben ~5 mA im Mittel – so viel wie der ganze Abstand zu Androids Schlafstrom.

## Wie Android es macht

- Android schläft, sobald kein Wakelock mehr gehalten wird (SystemSuspend: `wakeup_count` lesen, warten, bis keine
  Weckquelle aktiv ist, zurückschreiben, `mem`).
- Nach einem WLAN-Wecken hält bcmdhd das System über Kernel-Weckquellen wach: `wlan_oob_irq_wake` 500 ms
  (`OOB_WAKE_LOCK_TIMEOUT`, `dhd.h:2260`, gesetzt in `dhd_pcie_linux.c:3029`), `wlan_rx_wake` 100 ms je Paket
  (`DHD_PACKET_TIMEOUT_MS`), Ereignisse 1,5 s (`DHD_EVENT_TIMEOUT_MS`). Länger bleibt das System nur wach, wenn ein
  Programm selbst einen Wakelock nimmt (z. B. FCM beim Zustellen einer Nachricht).
- Nach Display aus gibt PowerManagerService seinen Display-Wakelock ab, sobald das Display aus ist; danach schläft
  das System, sobald die übrigen Wakelocks frei sind (typisch nach Bruchteilen einer Sekunde bis wenigen Sekunden).

## Messung: Was arbeitet nach dem Aufwachen? (`scripts/nach-wecken.sh 5 30 20`, r273)

- 5 × deep (RTC 30 s), danach 20 s lang alle 0,5 s die CPU-Auslastung und die aktiven Kernel-Weckquellen.
- systemd, logind, NetworkManager („wake requested“ → `CONNECTED_GLOBAL`), resolved und rtkit sind **~0,2 s nach
  dem Aufwachen fertig**. Danach liegt die Auslastung bei 0–4 % (Messung selbst eingerechnet).
- Kernel-Weckquellen: nur `wlan_txfl_wake`, höchstens bis +2 s.
- Die festen 20 s Nachlauf waren also fast vollständig Leerlauf.

## Umsetzung (Gerät r38) – bewusste Abweichung

Linux-Programme nehmen keine Wakelocks; ein sofortiges Wiedereinschlafen könnte Programme mitten in der Arbeit
anhalten (Nachricht empfangen und anzeigen, DHCP-Erneuerung). Ersatz für Androids Wakelocks:

- **Mindestfrist** 2 s nach einem Hintergrund-Wecken (`SCHLAF_NACH_WECKEN`), 5 s nach Display aus (`SCHLAF_NACH_AUS`).
- Danach schlafen, sobald im letzten 2-s-Takt **kein Kern über 10 %** lief (`AKTIV_SCHWELLE`, E/A-Warten zählt als
  beschäftigt) und **über wlan0 keine Pakete** liefen.
- **Obergrenze** wie bisher: 20 s nach Wecken (`SPAETESTENS_NACH_WECKEN`), 60 s nach Display aus
  (`SPAETESTENS_NACH_AUS`). Schlechter als bis r37 kann es damit nicht werden.
- Unverändert: logind-Sperren „sleep“/block (Medien, SSH) verhindern den Schlaf; Kernel-Weckquellen wertet der
  Schlafweg selbst aus (`wakeup_count`, Hook seit Gerät r33); am Kabel nie (außer `SCHLAF_AM_KABEL=ja`).
- Notschalter: in `/etc/oriole-s2idle.conf` `SCHLAF_NACH_WECKEN=20`, `SCHLAF_NACH_AUS=60`, `AKTIV_SCHWELLE=0`
  (= Verhalten bis r37), ganz aus `systemctl mask --now oriole-einschlafen.service`.

## Abnahme

`scripts/weck-takt.sh "neu alt" 600 60` (2026-11-27 09:12–09:33, Kernel r273, Gerät r38, deep, Display aus,
USB ab, Lader aus, RTC-Wecken jede Minute über einen Zeitgeber mit `WakeSystem`):

| Lauf | Schlafphasen | Wachzeit je Wecken (Dienst) | Ladung | Strom |
|---|---|---|---|---|
| neu (r38) | 10, 0 gescheitert | Mittel 4,9 s, höchstens 8,1 s | 6 mAh in 617 s | **35 mA** |
| alt (= r37: 20/60 s fest) | 10, 1 gescheitert | 20,1 s | 11 mAh in 614 s | **64 mA** |

- Ersparnis ~0,48 mAh je Wecken (1-mAh-Auflösung des Zählers: ±1 mAh je Lauf).
- Im letzten Takt vor dem Schlaf lag kein Kern über 2 %, WLAN-Pakete 0. Die Mindestfrist (2 s) plus der Takt des
  Dienstes (2 s) bestimmen die Wachzeit; die Aktivitätsprüfung verlängerte nur einzelne Weckungen.
- Offen: Verhalten bei echten WLAN-Weckungen mit Nutzdaten (Benachrichtigungen) im Alltag beobachten; Eintrag in
  `docs/offene-tests.md`.
