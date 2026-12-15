"""flach.py: kleiner FlatBuffers-Schreiber/-Leser ohne Fremdpakete (für usf.py auf dem Handy).

Der Schreiber baut wie Googles FlatBufferBuilder von hinten nach vorn und liefert deshalb dieselben Bytes wie
libusf.so (geprüft mit abgleich/). Unterstützt ist nur, was USF braucht: Tabellen mit Skalaren, Byte-, u32- und
Tabellenvektoren.
"""
import struct

GROESSE = {"b": 1, "B": 1, "h": 2, "H": 2, "i": 4, "I": 4, "f": 4, "q": 8, "Q": 8}


class Fehler(ValueError):
    """Nachricht ist kein gültiger FlatBuffer (oder zu kurz)."""


class Bauer:
    def __init__(self):
        self.b = b""            # fertiger Inhalt, neue Teile kommen nach vorn
        self.minalign = 1
        self.vtabellen = []     # (Bytes, Abstand vom Ende) für die Wiederverwendung gleicher vtables
        self.felder = None

    def _ausrichten(self, n, laenge=0):
        self.minalign = max(self.minalign, n)
        self.b = b"\0" * (-(len(self.b) + laenge) % n) + self.b

    def _skalar(self, fmt, wert):
        self._ausrichten(GROESSE[fmt])
        self.b = struct.pack("<" + fmt, wert) + self.b
        return len(self.b)

    def _verweis(self, ziel):
        self._ausrichten(4)
        return self._skalar("I", len(self.b) - ziel + 4)

    # --- Vektoren (vor der Tabelle anlegen, die darauf verweist); Rückgabe = Abstand vom Ende
    def bytes(self, daten):
        self._ausrichten(4, len(daten))
        self.b = bytes(daten) + self.b
        return self._skalar("I", len(daten))

    def text(self, s):
        """Zeichenkette wie USF: Bytevektor mit abschließender Null."""
        return self.bytes(s.encode() + b"\0")

    def u32s(self, werte):
        self._ausrichten(4, 4 * len(werte))
        self.b = struct.pack("<%dI" % len(werte), *werte) + self.b
        return self._skalar("I", len(werte))

    def verweise(self, ziele):
        self._ausrichten(4, 4 * len(ziele))
        for z in reversed(ziele):
            self._verweis(z)
        return self._skalar("I", len(ziele))

    # --- Tabelle: tabelle([(Feldnummer, Format, Wert), …]); Format "o" = Verweis auf einen Vektor, None = weglassen
    def tabelle(self, felder):
        anfang = len(self.b)
        orte = []
        for nr, fmt, wert in felder:
            if wert is None:
                continue
            orte.append((nr, self._verweis(wert) if fmt == "o" else self._skalar(fmt, wert)))
        ende = self._skalar("i", 0)
        anzahl = max([nr for nr, _ in orte], default=-1) + 1
        vt = [0] * anzahl
        for nr, ort in orte:
            vt[nr] = ende - ort
        roh = struct.pack("<%dH" % (2 + anzahl), 4 + 2 * anzahl, ende - anfang, *vt)
        for alt, ort in self.vtabellen:
            if alt == roh:
                break
        else:
            self.b = roh + self.b
            ort = len(self.b)
            self.vtabellen.append((roh, ort))
        p = len(self.b) - ende
        self.b = self.b[:p] + struct.pack("<i", ort - ende) + self.b[p + 4:]
        return ende

    def fertig(self, wurzel):
        self._ausrichten(self.minalign, 4)
        self._verweis(wurzel)
        return self.b


class Tabelle:
    """Lesezugriff auf eine Tabelle; fehlende Felder liefern den Vorgabewert."""

    def __init__(self, puffer, ort=None):
        self.p = puffer
        try:
            self.ort = struct.unpack_from("<I", puffer, 0)[0] if ort is None else ort
            self.vt = self.ort - struct.unpack_from("<i", puffer, self.ort)[0]
            if not 0 <= self.vt < len(puffer):
                raise Fehler("vtable außerhalb der Nachricht")
            self.vtlen = struct.unpack_from("<H", puffer, self.vt)[0]
            if self.vtlen < 4 or self.vt + self.vtlen > len(puffer):
                raise Fehler("vtable abgeschnitten")
        except struct.error as e:
            raise Fehler("Nachricht zu kurz") from e

    def _feld(self, nr):
        o = 4 + 2 * nr
        if o + 2 > self.vtlen:
            return 0
        w = struct.unpack_from("<H", self.p, self.vt + o)[0]
        return self.ort + w if w else 0

    def zahl(self, nr, fmt, vorgabe=0):
        o = self._feld(nr)
        if not o:
            return vorgabe
        try:
            return struct.unpack_from("<" + fmt, self.p, o)[0]
        except struct.error as e:
            raise Fehler("Feld %d außerhalb der Nachricht" % nr) from e

    def _vektor(self, nr, breite):
        o = self._feld(nr)
        if not o:
            return None
        try:
            v = o + struct.unpack_from("<I", self.p, o)[0]
            n = struct.unpack_from("<I", self.p, v)[0]
        except struct.error as e:
            raise Fehler("Vektor %d außerhalb der Nachricht" % nr) from e
        if v + 4 + n * breite > len(self.p):
            raise Fehler("Vektor %d abgeschnitten" % nr)
        return v + 4, n

    def bytes(self, nr):
        v = self._vektor(nr, 1)
        return self.p[v[0]:v[0] + v[1]] if v else None

    def text(self, nr):
        b = self.bytes(nr)
        return None if b is None else b.split(b"\0")[0].decode(errors="replace")

    def u32s(self, nr):
        v = self._vektor(nr, 4)
        return list(struct.unpack_from("<%dI" % v[1], self.p, v[0])) if v else []

    def tabellen(self, nr):
        v = self._vektor(nr, 4)
        if not v:
            return []
        return [Tabelle(self.p, o + struct.unpack_from("<I", self.p, o)[0])
                for o in range(v[0], v[0] + 4 * v[1], 4)]
