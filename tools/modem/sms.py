#!/usr/bin/env python3
"""SMS-PDUs lesen und schreiben (3GPP TS 23.040, 23.038), ohne Abhängigkeiten. Selbsttest: sms.py test

  lesen(pdu, mit_smsc=True) → dict(art, von, zeit, text, teil, port, daten, still)   DELIVER und STATUS-REPORT
  schreiben(nummer, text, ref, bericht=False) → [SUBMIT-PDU, …]     ohne SMSC, bei langen Texten mehrere
"""
import datetime
import sys

GSM = ("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\x1bÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§"
       "¿abcdefghijklmnopqrstuvwxyzäöñüà")
ERW = {0x0A: "\f", 0x14: "^", 0x28: "{", 0x29: "}", 0x2F: "\\", 0x3C: "[", 0x3D: "~", 0x3E: "]", 0x40: "|", 0x65: "€"}
ERW_R = {v: k for k, v in ERW.items()}


def entpacken(b, n, start=0):
    z = int.from_bytes(b, "little")
    return [(z >> (7 * i)) & 0x7F for i in range(start, n)]


def packen(werte, versatz=0):
    z = 0
    for i, w in enumerate(werte):
        z |= w << (7 * i + versatz)
    return z.to_bytes((7 * len(werte) + versatz + 7) // 8, "little")


def gsm_text(werte):
    aus, i = "", 0
    while i < len(werte):
        if werte[i] == 0x1B and i + 1 < len(werte):
            i += 1
            aus += ERW.get(werte[i], GSM[werte[i]])
        elif werte[i] != 0x1B:
            aus += GSM[werte[i]]
        i += 1
    return aus


def gsm_werte(t):
    """→ Septette oder None, wenn ein Zeichen nicht im GSM-Alphabet ist"""
    r = []
    for c in t:
        if c in ERW_R:
            r += [0x1B, ERW_R[c]]
        elif c != "\x1b" and c in GSM:
            r.append(GSM.index(c))
        else:
            return None
    return r


def halbbytes(b):
    return "".join("%x%x" % (x & 15, x >> 4) for x in b)


def adresse(b, i):
    n, art = b[i], b[i + 1]
    roh = b[i + 2:i + 2 + (n + 1) // 2]
    if art >> 4 & 7 == 5:
        a = gsm_text(entpacken(roh, n * 4 // 7))
    else:
        a = ("+" if art >> 4 & 7 == 1 else "") + halbbytes(roh)[:n].translate(str.maketrans("abcde", "*#abc"))
    return a, i + 2 + (n + 1) // 2


def zeit(b):
    w = [(x & 15) * 10 + (x >> 4) for x in b[:6]]
    z = (b[6] & 7) * 10 + (b[6] >> 4)
    zone = datetime.timezone(datetime.timedelta(minutes=15 * z * (-1 if b[6] & 8 else 1)))
    try:
        return datetime.datetime(2000 + w[0], *w[1:6], tzinfo=zone).isoformat()
    except ValueError:
        return None


def kodierung(dcs):
    """→ 7, 8 oder 16 Bit"""
    if dcs >> 6 in (0, 1):
        if dcs & 0x20:
            return 7
        return {0: 7, 1: 8, 2: 16, 3: 7}[dcs >> 2 & 3]
    if dcs >> 4 == 0xE:
        return 16
    if dcs >> 4 == 0xF:
        return 8 if dcs & 4 else 7
    return 7


def nutzdaten(b, udl, dcs, udhi):
    """→ Text, Teil (Nummer, Anzahl, laufend), Zielport, Rohdaten bei 8 Bit"""
    teil, port, art = None, None, kodierung(dcs)
    kopf = b[0] + 1 if udhi and b else 0
    if kopf:
        i = 1
        while i + 1 < kopf:
            t, n, d = b[i], b[i + 1], b[i + 2:i + 2 + b[i + 1]]
            if t == 0 and n == 3:
                teil = (d[0], d[1], d[2])
            elif t == 8 and n == 4:
                teil = (d[0] << 8 | d[1], d[2], d[3])
            elif t == 4 and n == 2:
                port = d[0]
            elif t == 5 and n == 4:
                port = d[0] << 8 | d[1]
            i += 2 + n
    if art == 7:
        return gsm_text(entpacken(b, udl, (kopf * 8 + 6) // 7)), teil, port, None
    if art == 16:
        return bytes(b[kopf:udl]).decode("utf-16-be", "replace"), teil, port, None
    return "", teil, port, bytes(b[kopf:udl])


def lesen(b, mit_smsc=True):
    b = bytes(b)
    i = b[0] + 1 if mit_smsc else 0
    kopf, mti = b[i], b[i] & 3
    if mti == 0:
        von, i = adresse(b, i + 1)
        pid, dcs = b[i], b[i + 1]
        z = zeit(b[i + 2:i + 9])
        udl = b[i + 9]
        text, teil, port, roh = nutzdaten(b[i + 10:], udl, dcs, kopf & 0x40)
        # still: Art 0 (PID 0x40), nur bestätigen, nie anzeigen (TS 23.040 9.2.3.9)
        return {"art": "sms", "von": von, "zeit": z, "text": text, "teil": teil, "port": port, "daten": roh, "still": pid == 0x40}
    if mti == 2:
        ref = b[i + 1]
        an, i = adresse(b, i + 2)
        return {"art": "bericht", "ref": ref, "von": an, "zeit": zeit(b[i:i + 7]), "zugestellt": zeit(b[i + 7:i + 14]),
                "stand": b[i + 14], "text": "", "teil": None}
    raise ValueError("unbekannte Art %d" % mti)


def schreiben(nummer, text, ref=0, bericht=False):
    international = nummer.startswith("+")
    z = nummer.lstrip("+")
    if not z or not all(c in "0123456789*#" for c in z) or len(z) > 20:
        raise ValueError("Nummer")
    h = z.translate(str.maketrans("*#", "ab")) + ("f" if len(z) % 2 else "")
    ziel = bytes([len(z), 0x91 if international else 0x81]) + bytes(int(h[i + 1] + h[i], 16) for i in range(0, len(h), 2))
    w = gsm_werte(text)
    if w is not None:
        dcs, einzel, mehr = 0, 160, 153
    else:
        w = [int.from_bytes(text.encode("utf-16-be")[i:i + 2], "big") for i in range(0, len(text.encode("utf-16-be")), 2)]
        dcs, einzel, mehr = 8, 70, 67
    if len(w) <= einzel:
        teile = [w]
    else:
        teile, i = [], 0
        while i < len(w):
            n = min(mehr, len(w) - i)
            # Umschaltzeichen und Ersatzpaare nicht trennen
            if i + n < len(w) and (w[i + n - 1] == 0x1B if dcs == 0 else 0xD800 <= w[i + n - 1] < 0xDC00):
                n -= 1
            teile.append(w[i:i + n])
            i += n
        if len(teile) > 255:
            raise ValueError("zu lang")
    aus = []
    for k, t in enumerate(teile):
        udh = bytes([5, 0, 3, ref & 255, len(teile), k + 1]) if len(teile) > 1 else b""
        if dcs == 0:
            d = udh + packen(t, 1) if udh else packen(t)  # 6 Byte Kopf = 48 Bit, 1 Füllbit bis Septett 7
            udl = len(t) + (7 if udh else 0)
        else:
            d = udh + b"".join(x.to_bytes(2, "big") for x in t)
            udl = len(d)
        aus.append(bytes([0x01 | (0x40 if udh else 0) | (0x20 if bericht else 0), 0]) + ziel + bytes([0, dcs, udl]) + d)
    return aus


def test():
    # Bekannte Beispiele (TS-konforme PDUs aus der Literatur)
    p = lesen(bytes.fromhex("07911326040000F0040B911346610089F60000208062917314080CC8F71D14969741F977FD07"))
    assert p["von"] == "+31641600986" and p["text"] == "How are you?" and p["zeit"].startswith("2002-08-26T19:37:41"), p
    assert zeit(bytes.fromhex("62211291730040")) == "2026-12-21T19:37:00+01:00"  # 0x40 = 4 Viertelstunden
    assert zeit(bytes.fromhex("62211291730048"))[-6:] == "-01:00"
    assert schreiben("+31641600986", "How are you?")[0].hex().upper() == "01000B911346610089F600000CC8F71D14969741F977FD07"
    # Hin und zurück: SUBMIT-Nutzdaten in ein DELIVER umbauen
    def rund(text):
        teile = []
        for s in schreiben("+491710000000", text, 77):
            i = 2 + 2 + (s[2] + 1) // 2
            d = bytes([0, s[0] & 0x40]) + s[2:i] + bytes([0, s[i + 1]]) + bytes.fromhex("62211291730040") + s[i + 2:]
            teile.append(lesen(d))
        assert len(teile) == 1 or [t["teil"] for t in teile] == [(77, len(teile), k + 1) for k in range(len(teile))]
        assert all(t["von"] == "+491710000000" for t in teile)
        return "".join(t["text"] for t in teile), len(teile)
    for t in ("a", "abcdefg", "abcdefgh", "Grüße aus Österreich: 5 € [ok] {x}", "x" * 160, "x" * 161, "€" * 80, "€" * 81,
              "äöüß" * 100, "Привет 👋", "👋" * 35, "👋" * 36, "ẞ" * 70, "ẞ" * 200, "a" * 152 + "€" + "b" * 50, ""):
        r, n = rund(t)
        assert r == t, (t, r)
    # Absender als Text, Zustellbericht
    p = lesen(bytes.fromhex("00" + "04" + "0DD0D4F29C0E6A96E7" + "0000" + "62211291730040" + "01" + "61"))
    assert p["von"] == "Test Me", p
    p = lesen(bytes.fromhex("00" + "06" + "2A" + "0C91947100000000" + "62211291730040" + "62211291830040" + "00"))
    assert (p["art"], p["ref"], p["von"], p["stand"]) == ("bericht", 42, "+491700000000", 0), p
    print("alles in Ordnung")


if __name__ == "__main__" and sys.argv[1:] == ["test"]:
    test()
