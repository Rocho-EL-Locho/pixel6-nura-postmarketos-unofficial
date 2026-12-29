# Zweiter Anruf, Anrufe ohne LTE, USSD, Mailbox, Kartenschacht (#37, #38, #41)

Stand 2026-12-29. **Nur am PC geprüft**, gegen ein nachgebildetes Modem. Am Handy ist davon noch nichts gelaufen.
Repo `oriole-modem`, Zweig `sim-slot` (enthält `sim-pin-1.3` und `calls-next`), nur Forgejo.

## Was der Dienst jetzt kann

| Thema | Verhalten |
|---|---|
| Zweiter Anruf | erscheint als „wartend“. `Accept` hält den ersten und nimmt an, `HoldAndAccept` wechselt, `HangupAndAccept` legt auf und nimmt an. Der zweite wird erst angenommen, wenn das Modem das Halten bestätigt hat; geht etwas schief, kommt der erste zurück |
| Gehaltener Anruf | kommt von selbst zurück, sobald der andere endet. Android macht das nur, wenn man selbst auflegt; hier immer, weil keine Telefon-App einen Knopf dafür hat |
| Dritter Anruf | wie bei Android: der gehaltene wird beendet, erst dann wird angenommen |
| Ohne VoLTE | wählt und empfängt über 2G/3G, auch wenn das Modem es selbst verlangt (Endgrund 128) |
| Wechsel LTE → 2G im Gespräch | derselbe Anruf läuft weiter. Bisher hätte die App ihn als beendet gezeigt, während er weiterlief |
| USSD | über LTE, auch Menüs mit Antwort |
| Mailbox | Hinweis über SIP oder als besondere SMS; kommt nicht mehr als leere Nachricht an |
| Kartenschacht | Steckplatz 1 eSIM, 2 Schacht: `mmcli -m any --set-primary-sim-slot=2` |
| Anzeige | `oriole-call-notes` (Benutzerdienst für Plasma): Benachrichtigungen mit Knöpfen für zweiten Anruf, gehaltenen Anruf, verpassten zweiten Anruf, Mailbox |
| Bluetooth-Headset | `AT+CHLD=2` hält und wechselt |

Plasmas Telefon-App (6.8.4) meldet nur einen Anruf, der allein klingelt, und kennt keinen Knopf für einen gehaltenen
(`notification-manager.cpp`, `active-call-model.cpp`). Darum der eigene Benutzerdienst statt eines Forks.

**Notruf:** daran wurde nichts gebaut (#11 zurückgestellt). Nebenwirkung: Ohne VoLTE-Anmeldung endete auch die 112 bisher mit einem
Fehler. Jetzt geht sie wie jede andere Nummer als normaler Anruf ins 2G-Netz. Ob das Netz ihn annimmt, ist ungeprüft.

## Nachrichten (SIT)

Alle 575 Nummern und Namen stehen in der Sprungtabelle von `rcmMsgToString` (`vendor.radio.protocol.sit.base.so`). Versatz ab den Daten.

| Nummer | Zweck | Aufbau | Quelle |
|---|---|---|---|
| 0x0D09 | IMS-Anruf halten, zurückholen | Art (1 halten, 2 zurück, 6 zusammenlegen), Anrufnummer. Antwort nur „angenommen“ | ShannonIms `RilReqCallManage` |
| 0x0D31 | Meldung: Ergebnis dazu | Ergebnis (0 gut), Anrufnummer, Fehler, Art | `RilIndCallManage` |
| 0x0D00, Art 16 | USSD senden | wie Wählen, Text im Nummernfeld | `DialCallType.TYPE_USSD`, `RilReqDial` |
| 0x0D21 / 0x0D24 | Meldung: USSD-Text / Antwort darauf | Sprache, u16 Länge, Text, Klingelart, Zustand (1 = wartet), Fehler / Länge, Text (höchstens 32) | `RilIndOnUssd`, `RilReqSendUssdInfo` |
| 0x0D87 | Meldung: Mailbox | u16 Länge, Text wie in RFC 3842 | `RilIndMwiInfo` |
| 0x0000 | Anrufliste (2G/3G) | u32 Anzahl, je Eintrag 0x147, 0x14B oder 0x16C Byte: Zustand, u32 Nummer +1, Art der Rufnummer +5, Konferenz +9, ankommend +0xA, Länge +0xE, Rufnummer +0xF | `ProtocolGetCurrentCallAdapter` |
| 0x0001 | Wählen, 0x5C Byte | Anrufart 1, 0, Länge, Nummer (0x52), +0x55 0x10 mit „+“ sonst 0x20, +0x56 1, +0x57 Rufnummernanzeige | `BuildDial`, `SitRilValueTable` |
| 0x0004, 0x0504, 0x0502 | annehmen, ablehnen, halten und wechseln | leer | `BuildAnswer`, `BuildUdub`, `BuildSwitchWaitingOrHoldingAndActive` |
| 0x0008 | auflegen | u32 Nummer, u32 1 (2 bei mehreren Anrufen) | `BuildHangup`, `BuildHangupMulti` |
| 0x0009, 0x000A | Meldung: Anrufliste geändert, es klingelt | leer, die Liste muss gelesen werden | `CallStateChangedHandler` |
| 0x000C | Meldung: Übergabe LTE → 2G | Art, Stand (0 beginnt, 1 fertig, 4 gescheitert) | `RilIndSrvccHo` |
| 0x024E | Meldung: Karte gesteckt oder gezogen | – | Name belegt |

Der Steckplatz wird mit `AT+CSUS` gewählt (am 2026-12-16 am Handy benutzt), nicht mit 0x0250: Dessen Zuordnung auf dem Pixel 6 ist nicht belegt.

## Schalter

`/var/lib/modem/service.json`: `"cs_calls": false` (keine Anrufe ohne VoLTE), `"sim_slot": 1`. Anzeige aus:
`systemctl --user mask --now oriole-call-notes`.

## WLAN-Anrufe: machbar, aber ein eigenes Projekt

**So macht es Android** (Werksabbild, `Iwlan.apk`, `wfc-pkt-router`, ShannonIms):
1. Ein IPsec-Tunnel (IKEv2) zum Anbieter, angemeldet mit der SIM (EAP-AKA). Er liefert eine Adresse und den Sprachserver (P-CSCF).
2. Das Modem spricht weiter selbst SIP und RTP. `wfc-pkt-router` reicht seine IP-Pakete über `/dev/umts_wfc0` in den Tunnel.
3. Die Anmeldung läuft wie bei VoLTE über 0x0D08, nur mit Netzart 2 (WLAN), WLAN-Adresse und Schnittstellennummer.
4. Dazu Regeln, wann gewechselt wird, und die Übergabe laufender Gespräche.

**Was es dafür unter Linux gibt**

| Baustein | Stand |
|---|---|
| Gegenstelle der Telekom | `epdg.epc.mnc001.mcc262.pub.3gppnetwork.org` ist im öffentlichen DNS (heute 12 Adressen) |
| Tunnel | strongSwan 6.2.0 in Alpine mit `eap-aka`; `p-cscf` ist nicht eingeschaltet, eigener Bau nötig |
| SIM-Anmeldung | fehlt: kleines Zusatzmodul, das die SIM über das Modem fragt (0x020B oder `AT+CSIM`) |
| Kernel | `XFRM_INTERFACE` und `INET6_ESP` sind aus |
| Pakete zum Modem | `/dev/umts_wfc0` gibt es in unserem `cpif` schon; ein Ersatz für `wfc-pkt-router` fehlt, sein Protokoll ist noch zu lesen |
| Anmeldung | Vorlage vorhanden (`RilReqAddPdnInfo`), noch umzusetzen |
| Übergabe | offen, größter Brocken |

**Akku:** Der Tunnel muss hinter einem Router regelmäßig ein Lebenszeichen schicken, sonst kommen keine Anrufe an. Das kostet Schlaf. Android
lässt das den WLAN-Chip erledigen; ob unser `bcmdhd` das unter Linux kann, ist nicht geprüft.

**Empfehlung:** Erst 2G und VoLTE am Handy abnehmen. WLAN-Anrufe danach als eigenes Issue, zuerst nur „Anmeldung über WLAN bei ausgeschaltetem LTE“,
ohne Übergabe. Lohnt sich vor allem, wenn zu Hause oder im Büro kaum Empfang ist. Der Vertrag muss WLAN-Anrufe erlauben.

## Prüfung am Handy

**Ohne Anruf (macht Claude, nur lesend):** Paket einspielen, neu starten, `tools/probes/telephony-check.py` als root. Erwartet: alles `ok`.

**Mit dir, der Reihe nach** (zwei weitere Telefone, deren Besitzer Bescheid wissen):
1. Normaler Anruf hin und zurück wie bisher (VoLTE). Erst wenn das stimmt, weiter.
2. Während des Gesprächs vom dritten Telefon anrufen lassen: kurze Vibration, Benachrichtigung „Zweiter Anruf“. „Ablehnen“: Das Gespräch läuft weiter.
3. Noch einmal, „Halten und annehmen“: Ton vom zweiten. „Wechseln“ zweimal hin und her. Zweiten auflegen: Der erste ist wieder da.
4. Noch einmal, „Auflegen und annehmen“.
5. Nur 2G: `mmcli -m any --set-allowed-modes=2g`, dann ein Anruf in jede Richtung, beide Seiten hören sich, Lautstärketasten gehen. Danach
   `mmcli -m any --set-allowed-modes='2g|4g' --set-preferred-mode=4g`. Laufendes Mobilfunk-Internet reißt dabei kurz ab.
6. `mmcli -m any --3gpp-ussd-initiate='*100#'`: Antwort des Anbieters. Kostet nichts.
7. Mailbox: Anruf verpassen, Nachricht hinterlassen lassen. Erwartet: Benachrichtigung mit „Mailbox anrufen“.
8. Kartenschacht mit einer SIM ohne PIN: Steckplatz 2, Netz, SMS, Daten, Anruf; zurück mit Steckplatz 1.

**Was schiefgehen kann:** Der Gesprächston über 2G ist nie erprobt. Bleibt er stumm, auflegen; VoLTE ist davon nicht betroffen.
**Rückweg:** `oriole-modem` 1.3.0 aus `@oriole`.
