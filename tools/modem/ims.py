# SPDX-License-Identifier: GPL-3.0-or-later
"""IMS (VoLTE) am Samsung Shannon 5123: Nachrichten und Ablauf der Anmeldung.

Ablauf und Aufbau der AIMS-Nachrichten stammen aus dem ModemManager-Plugin „shannon“ von TheNoswad
(https://github.com/TheNoswad/pixel6-mainline-nura, temp/modemmanager/0003-plugin-shannon.patch, mm-shannon-ims.c,
GPL-3.0-or-later), dort aus Androids App ShannonIms gelesen. Hier neu in Python geschrieben.

Das Modem spricht SIP und RTP selbst. Der AP baut nur die IMS-Datenverbindung auf (APN „ims“, cid 2), nennt dem Modem
Adressen und P-CSCF und bekommt Anmeldung und Anrufe als Meldungen.
"""
import struct

CID = 2
SETUP, DEACT, LISTE = 0x600, 0x601, 0x602
VOICE_OP = 0x91A
DIAL, RING, ANSWER, HANGUP, STATUS, REGISTRIERT = 0xD00, 0xD01, 0xD02, 0xD03, 0xD04, 0xD05
HIDDEN_MENU, ADD_PDN, DTMF = 0xD07, 0xD08, 0xD0A
SMS_SENDEN, SMS_SENDEN_MEHR, SMS_OK, SMS_NEU, SMS_BERICHT = 0xD1B, 0xD1C, 0xD1D, 0xD1E, 0xD20
DEL_PDN, STACK_START, STACK_STOP = 0xD38, 0xD39, 0xD3A
AUDIO_TAKT, AUDIO_WEG, STUMM = 0xA0A, 0xA05, 0xA00
SPRACHBAND = 0xA0C       # Meldung: Byte 8 = Bandbreite (0 8 kHz, 1 16 kHz, 8 32 kHz, 9 48 kHz; libsitril, libgooglerilaudio)
# Zustand des Modems → MMCallState (1 wählt, 2 klingelt dort, 3 klingelt hier, 4 spricht, 5 gehalten, 6 klopft an, 7 Ende)
ZUSTAND = {0: 4, 1: 5, 2: 1, 3: 2, 4: 3, 5: 6, 6: 7, 7: 5, 8: 5}


def datenruf(cid, apn, pdp=3, art=0, pcscf=0, nutzer="", kennwort="", auth=0):
    """0x0600 in der zweiten Fassung (0x27E Byte). Die kurze lehnen Betreiberpakete mit URSP-Regeln für jeden anderen
    APN als den der Anmeldung mit Grund 2253 (MATCH_ALL_RULE_NOT_ALLOWED) ab."""
    d = bytearray(0x27E)  # Versatz wie in der ganzen Nachricht
    d[0x0C], d[0x0D], d[0x0E], d[0x0F] = cid, 14, 1 if art else 0, art
    a = apn.encode()[:100]
    d[0x10:0x10 + len(a)] = a
    for v, w in ((0x75, nutzer), (0xA7, kennwort)):
        w = w.encode()[:49]
        d[v:v + len(w)] = w
    d[0xD9], d[0xDA], d[0xDB] = auth, pdp, pcscf
    d[0xF5] = 1
    d[0xFC:0x100] = d[0x101:0x105] = b"\xff" * 4   # keine Netzscheibe
    d[0x105], d[0x106] = 1, 2                       # matchAllRuleAllowed, Verkehr nach DNN
    d[0x10A:0x10A + len(a)] = a
    return bytes(d[12:])


def eintrag(liste, cid):
    """Eintrag einer Datenverbindung aus 0x0602"""
    if not liste or not liste[0]:
        return None
    n = (len(liste) - 1) // liste[0]
    for i in range(liste[0]):
        e = liste[1 + i * n:1 + (i + 1) * n]
        if len(e) >= 0x7F and e[2] == cid and e[3]:
            return e
    return None


def pdn(e):
    """Adressen aus einem Eintrag; None ohne Adresse oder ohne P-CSCF"""
    v4, v6 = e[5:9], e[9:25]
    p4 = [e[0x43 + 4 * i:0x47 + 4 * i] for i in range(3)]
    p6 = [e[0x4F + 16 * i:0x5F + 16 * i] for i in range(3)]
    r = {"v4": v4, "v6": v6, "p4": [x for x in p4 if any(x)], "p6": [x for x in p6 if any(x)],
         "dns": [(e[0x1A:0x1E], e[0x1E:0x2E]), (e[0x2E:0x32], e[0x32:0x42])]}
    return r if (any(v4) or any(v6)) and (r["p4"] or r["p6"]) else None


def menue(hersteller, modell, stand, geraet, version, kennung):
    """HIDDEN_MENU, zwei Teile: Zeiten und Gerätekennung; Video (keins)"""
    def zahl(t, v):
        return struct.pack("<Hi", t, v)

    def text(t, v):
        return struct.pack("<H", t) + v.encode() + b"##"
    d = b"".join(zahl(t, 30) for t in (523, 527, 529, 531, 533))
    d += text(772, hersteller) + text(773, modell) + text(774, stand) + text(775, geraet) + text(776, version) + text(519, kennung)
    d += b"".join(zahl(t, v) for t, v in ((1044, 1), (1045, 1), (1080, 0), (1081, 0), (1082, 0), (1084, 0)))
    m = bytes([3, 3, 0]) + bytes(15)
    return struct.pack("<BH", 1, len(d)) + d, struct.pack("<BH", 0, len(m)) + m


def add_pdn(p):
    h4, h6 = any(p["v4"]), any(p["v6"])
    b = bytes([2, 3 if h4 and h6 else 2 if h6 else 1]) + p["v4"] + p["v6"]
    b += bytes([17, 0, 0, 1, 0, 0]) + struct.pack("<H", 0x23) + bytes([0, 0, 1]) + bytes(6)
    b += bytes([len(p["p4"])]) + b"".join(p["p4"]) + bytes([len(p["p6"])]) + b"".join(p["p6"])
    b += b"".join(a + c for a, c in p["dns"])
    b += bytes(23) + bytes(4) + bytes(10) + bytes(4) + bytes(2) + bytes(4) + bytes(33)
    s = bytes([1, 0, 8, 0]) + bytes(8)
    return b + struct.pack("<H", len(s)) + s


def nummer(b):
    """„<sip:+49…@host;user=phone>“ → „+49…“"""
    t = b.split(b"\0")[0].decode("latin1").strip().lstrip("<")
    if t[:4].lower() in ("sip:", "tel:"):
        t = t[4:]
    for c in "@;>":
        t = t.split(c)[0]
    return t


def waehlen(n):
    b = n.encode()[:513]
    return (struct.pack("<HBH", 1, 0, len(b)) + b).ljust(679, b"\0")


def annehmen():
    return struct.pack("<HHH", 1, 1, 0)


def auflegen(nr, ablehnen=False):
    return bytes([nr, 1, 2 if ablehnen else 0])


def ton(nr, zeichen):
    return bytes([nr, 0, ord(zeichen)])


def klingelt(d):
    """0x0d01 → (Nummer des Anrufs, Rufnummer)"""
    if len(d) < 5:
        return None
    n = struct.unpack_from("<H", d, 3)[0]
    return d[2], nummer(d[5:5 + n])


def status(d):
    """0x0d04 → dict(nr, zustand wie MMCallState, grund, gegenstelle)"""
    o = [0]

    def u8():
        o[0] += 1
        return d[o[0] - 1]

    def u16():
        o[0] += 2
        return d[o[0] - 2] | d[o[0] - 1] << 8

    def feld():
        n = u16()
        o[0] += n
        if o[0] > len(d):
            raise IndexError
        return d[o[0] - n:o[0]]
    try:
        u16()
        r = {"nr": u8(), "zustand": ZUSTAND.get(u8(), 0), "grund": 0, "gegenstelle": ""}
        mehrere, n = u8(), u8()
        if mehrere:
            for _ in range(n):
                u8(), u8(), feld()
        u8()
        r["grund"] = u8()
        u8()
        feld()
        u16()
        a = feld()
        u16()
        u8()
        b = feld()
        r["gegenstelle"] = nummer(b) or nummer(a)
        r["verbunden"] = nummer(a)
    except IndexError:
        if o[0] < 4:
            return None
    return r
