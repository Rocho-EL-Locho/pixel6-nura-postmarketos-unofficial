#!/usr/bin/env python3
"""Prüfungen für usf.py. Ohne weiteres nur die Teile ohne AoC; mit USF_SERVER=<Startbefehl> (setzt abgleich.sh)
zusätzlich gegen Googles USF-Server aus libusf.so."""
import contextlib
import io
import os
import shlex
import struct
import subprocess
import sys
import time
import unittest

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import usf  # noqa: E402
from flach import Bauer, Fehler, Tabelle  # noqa: E402

SKRIPTE = os.path.join(H, "../../quellen/usf-rea/registry/sensors/registry")     # proprietär, nicht im Repo
BEISPIEL = """# Kommentar
?+0x30000:0xFFFF0000
?-0x32000:0xFFFFF000
+/dev/ein/0
bus=i2c0   # Anmerkung
+/dev/ftm5/0
bus_name=spi0
+/vsc
single_tap_enable=1
long_press_enable=1
quick_pick_up_enable=1
+/
reg_script=beispiel.reg
+/tbn
tbn_mode=1
+/dev/ftm5x
name=bleibt
"""


def lokal_lesen(text):
    """Unabhängiger Skriptleser für den Vergleich mit Googles Registry: {Knoten: {Name: Wert}}."""
    baum, knoten = {}, None
    for z in text.splitlines():
        z = z.split("#")[0].strip()
        if z.startswith("+"):
            knoten = z[1:]
            baum.setdefault(knoten, {})
        elif z and z[0] not in "?&":
            n, w = z.split("=", 1)
            baum[knoten][n] = w
    return baum


class OhneAoc(unittest.TestCase):
    def test_flach_hin_und_zurueck(self):
        b = Bauer()
        t, v = b.text("grün"), b.u32s([1, 2, 0xFFFFFFFF])
        n = b.fertig(b.tabelle([(0, "o", t), (2, "o", v), (3, "q", -5), (4, "B", 1), (6, "f", 0.5)]))
        a = Tabelle(n)
        self.assertEqual((a.text(0), a.bytes(1), a.u32s(2), a.zahl(3, "q"), a.zahl(4, "B"), a.zahl(5, "i", 9),
                          a.zahl(6, "f"), a.zahl(40, "i")), ("grün", None, [1, 2, 0xFFFFFFFF], -5, 1, 9, 0.5, 0))

    def test_kaputte_nachrichten_werfen_fehler(self):
        n = usf.anfrage(usf.GET_SERVER, 1, 1, usf.mit_vektor(b"x" * 16))
        for l in range(len(n)):
            with contextlib.suppress(Fehler):
                Tabelle(n[:l]).bytes(1)
        with self.assertRaises(Fehler):
            Tabelle(b"\xff" * 16)

    def test_messwerte(self):
        roh = struct.pack("<4I", 1, 7, 42, 3 << 26 | 2 << 16 | 1)
        roh += struct.pack("<Q3f", 3 << 60 | 123456789, 0.5, -1, 9.75) + struct.pack("<Q3f", 223456789, 1, 2, 3)
        self.assertEqual(usf.messwerte(roh), (7, 42, 1, [(123456789, 3, (0.5, -1, 9.75)), (223456789, 0, (1, 2, 3))]))
        for kaputt in (roh[:-1], roh[:8], struct.pack("<I", 2) + roh[4:]):
            with self.assertRaises(Fehler):
                usf.messwerte(kaputt)

    def test_touch_schutz(self):
        text, was = usf.ohne_touch(BEISPIEL)
        b = lokal_lesen(text)
        self.assertEqual(set(b), {"/dev/ein/0", "/vsc", "/", "/dev/ftm5x"})
        self.assertEqual(b["/vsc"], {"single_tap_enable": "0", "long_press_enable": "0", "quick_pick_up_enable": "1"})
        self.assertEqual(len(was), 4)
        self.assertEqual(usf.ohne_touch(text), (text, []))

    def test_filter(self):
        for cdt, soll in ((0x30000, True), (0x34100, True), (0x32110, False), (0x40000, False), (0, False)):
            self.assertEqual(usf.passt(BEISPIEL, cdt, 0), soll, hex(cdt))
        self.assertTrue(usf.passt("+/x\na=1\n", 0, 0))

    def test_kennung(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(d + "/plat"); os.makedirs(d + "/config")
            for n, w in (("product", 3), ("stage", 4), ("major", 1), ("minor", 0), ("variant", 2)):
                with open("%s/plat/%s" % (d, n), "wb") as f:
                    f.write(w.to_bytes(4, "big"))
            with open(d + "/config/pcbcfg", "wb") as f:
                f.write(b"MLB-12\0")
            self.assertEqual(usf.geraetekennung(d), (0x34102, 12))
        self.assertEqual(usf.geraetekennung("/gibt/es/nicht"), (0, 0))


class Geraetetreiber(unittest.TestCase):
    def test_laengen_wie_aoc_channel_dev(self):
        """write() und read() des Kanaltreibers zählen 4 Byte Kanalnummer mit (am Handy gesehen 2026-12-16)."""
        from unittest import mock
        k = usf.AocKanal.__new__(usf.AocKanal)
        k.fd = [100, 101]
        n = usf.huelle(usf.ANTWORT, usf.mit_zahl(5))
        with mock.patch("os.write", side_effect=lambda fd, d: len(d) + 4) as w:
            k.sende(n, True)
            self.assertEqual(w.call_args[0], (101, n))
        with mock.patch("os.write", side_effect=lambda fd, d: len(d) - 1), self.assertRaises(usf.UsfFehler):
            k.sende(n)
        with mock.patch("select.select", return_value=([101], [], [])), \
                mock.patch("os.read", return_value=n + b"\xde\xad\xbe\xef"):
            kanal, d = k.lies(1)[0]
        self.assertEqual((kanal, Tabelle(Tabelle(d).bytes(1)).zahl(0, "I")), (1, 5))


class FalscherAoc:
    """Kleinster AoC-Ersatz für den Befehl „messen“: ein Beschleunigungssensor, zwei Messwerte nach dem Start."""

    def __init__(self, stapeln=False):
        self.post, self.gestartet, self.gestoppt, self.stapeln = [], None, None, stapeln

    def antwort(self, typ, nr, nutzlast=None, fehler=None):
        b = Bauer()
        v = None if nutzlast is None else b.bytes(nutzlast)
        n = usf.huelle(usf.ANTWORT, b.fertig(b.tabelle([(3, "o", v), (0, "i", typ), (1, "i", nr), (2, "i", fehler)])))
        self.post += [(0, t) for t in usf.zerlegen(n, 80)]           # Antworten absichtlich in Fragmenten

    def sende(self, n, nicht_wecken=False):
        a = Tabelle(Tabelle(n).bytes(1))
        typ, nr, handle, t = a.zahl(0, "i"), a.zahl(1, "i"), a.zahl(2, "i"), Tabelle(a.bytes(3)) if a.bytes(3) else None
        if typ == usf.GET_SERVER:
            self.antwort(typ, nr, usf.mit_zahl(2))
        elif typ == usf.SENSOR_LISTE:
            b = Bauer()
            v = b.u32s([9])
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", v)])))
        elif typ == usf.SENSOR_INFO:
            b = Bauer()
            name, her, pfad = b.text("LSM6DSR Accelerometer"), b.text("STMicro"), b.text("/dev/lsm6dsr/0/accel")
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", name), (1, "i", 1), (2, "f", 156.9), (3, "q", 2500000),
                                                     (7, "o", her), (8, "B", 1), (9, "f", 0.00479),
                                                     (10, "o", pfad)])))
        elif typ == usf.START:
            self.gestartet = (handle, nicht_wecken, t.zahl(0, "i"), t.zahl(1, "q"), t.zahl(3, "B"), t.zahl(5, "B"))
            self.antwort(typ, nr, usf.mit_zahl(77))
            for abo, x in ((77, 9.5), (78, 1.0), (77, 9.75)):          # 78 = fremdes Abo, darf nicht erscheinen
                m = usf.huelle(usf.MESSWERTE, struct.pack("<4IQ3f", 1, 1, abo, 3 << 26 | 1 << 16 | 1, 10**9, 0, 0, x))
                if self.stapeln:
                    b = Bauer()
                    e = b.tabelle([(0, "o", b.bytes(m))])
                    v = b.verweise([e])
                    m = usf.huelle(usf.STAPEL, b.fertig(b.tabelle([(0, "o", v)])))
                self.post.append((1, m))
        elif typ == usf.STOPP:
            self.gestoppt = t.zahl(0, "I")
            self.antwort(typ, nr)

    def lies(self, frist):
        if not self.post:
            time.sleep(min(frist, 0.02))
            return []
        return [self.post.pop(0)]

    def zu(self):
        pass


class Messen(unittest.TestCase):
    def test_messen(self):
        for stapeln in (False, True):
            f, aus = FalscherAoc(stapeln), io.StringIO()
            with contextlib.redirect_stdout(aus):
                self.assertEqual(usf.main(["messen", "accelerometer", "--rate", "1000", "--zeit", "0.1"], f), 0)
            self.assertEqual(f.gestartet, (9, True, 1, 2500000, 1, 1))     # Rate auf das Minimum des Sensors begrenzt
            self.assertEqual(f.gestoppt, 77)
            self.assertIn("2 Messwerte", aus.getvalue())
            self.assertIn("9.75000", aus.getvalue())
            self.assertNotIn(" 1.00000\n", aus.getvalue())

    def test_unbekannter_sensor(self):
        with contextlib.redirect_stderr(io.StringIO()) as fehler:
            self.assertEqual(usf.main(["messen", "gibtsnicht"], FalscherAoc()), 1)
        self.assertIn("gibtsnicht", fehler.getvalue())

    def test_sensoren(self):
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            self.assertEqual(usf.main(["sensoren"], FalscherAoc()), 0)
        self.assertIn("LSM6DSR Accelerometer", aus.getvalue())
        self.assertIn("400.0", aus.getvalue())
        self.assertIn("156.9", aus.getvalue())

    def test_schon_geladen(self):
        class Geladen(FalscherAoc):
            def sende(self, n, nicht_wecken=False):
                a = Tabelle(Tabelle(n).bytes(1))
                if a.zahl(0, "i") != usf.REG_LESEN:
                    return super().sende(n)
                b = Bauer()
                p = b.tabelle([(0, "o", b.text("loaded")), (1, "o", b.text("1"))])
                v = b.verweise([p])
                self.antwort(usf.REG_LESEN, a.zahl(1, "i"), b.fertig(b.tabelle([(0, "o", v)])))
        with contextlib.redirect_stderr(io.StringIO()) as fehler:
            self.assertEqual(usf.main(["laden", __file__, "--cdt", "1"], Geladen()), 1)
        self.assertIn("schon", fehler.getvalue())


class Server:
    """Kanal zum Prüfprogramm abgleich/usf-server.c (gleiche Schnittstelle wie usf.AocKanal)."""

    def __init__(self):
        self.p = subprocess.Popen(shlex.split(os.environ["USF_SERVER"]), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE)
        z = b""
        while b"bereit" not in z:
            z = self.p.stderr.readline()
            if not z:
                raise RuntimeError("usf-server startet nicht")
        os.set_blocking(self.p.stdout.fileno(), False)
        os.set_blocking(self.p.stderr.fileno(), False)
        self.rest, self.andere = b"", []
        self.laengen = []

    def roh(self, art, n):
        self.p.stdin.write(struct.pack("<IB", len(n), art) + n)
        self.p.stdin.flush()

    def sende(self, n, nicht_wecken=False):
        self.roh(0, n)

    def lies(self, frist):
        ende, aus = time.monotonic() + frist, []
        while not aus and time.monotonic() < ende:
            d = self.p.stdout.read()
            if not d:
                if self.p.poll() is not None:
                    raise usf.UsfFehler("usf-server ist abgestürzt (%s)" % self.p.returncode)
                time.sleep(0.005)
                continue
            self.rest += d
            while len(self.rest) >= 5:
                l, art = struct.unpack_from("<IB", self.rest)
                if len(self.rest) < 5 + l:
                    break
                n, self.rest = self.rest[5:5 + l], self.rest[5 + l:]
                if art == 0:
                    self.laengen.append(l)
                    aus.append((0, n))
                else:
                    self.andere.append((art, n))
        return aus

    def bis_status(self):
        """Mitgeschnittene Sendebytes (Art 2) und der Status (Art 1) nach einem Befehl an das Prüfprogramm."""
        ende = time.monotonic() + 10
        while not any(a == 1 for a, _ in self.andere):
            assert time.monotonic() < ende, "keine Antwort vom Prüfprogramm"
            self.lies(0.05)
        a, self.andere = self.andere, []
        return [n for art, n in a if art == 2], [n[0] for art, n in a if art == 1][0]

    def meldungen(self):
        return (self.p.stderr.read() or b"").decode(errors="replace")

    def zu(self):
        pass

    def ende(self):
        self.p.kill()
        self.p.communicate()


@unittest.skipUnless(os.environ.get("USF_SERVER"), "nur mit abgleich/abgleich.sh")
class GegenGoogle(unittest.TestCase):
    def setUp(self):
        self.s = Server()
        self.addCleanup(self.s.ende)
        self.k = usf.Klient(self.s)

    def test_server_und_echo(self):
        h = [self.k.server(u) for u in (usf.UUID_REGISTRY, usf.UUID_SENSOREN)]     # den Zeitserver hat nur die Firmware
        self.assertEqual(len(set(h)), 2)
        self.assertNotIn(0, h)
        for l in (1, 4, 900, 5000):
            d = bytes(i * 7 & 255 for i in range(l))
            self.assertEqual(self.k.frage(usf.ECHO, h[0], usf.mit_vektor(d)).bytes(0), d)
        self.assertLessEqual(max(self.s.laengen), usf.MAX_NACHRICHT)      # 5000 Byte kamen in Fragmenten zurück

    def test_unbekannter_server(self):
        with self.assertRaises(usf.UsfFehler) as e:
            self.k.server(b"\x55" * 16)
        self.assertEqual(e.exception.nr, 7)

    def test_sendebytes_wie_google(self):
        self.s.roh(2, usf.UUID_REGISTRY)
        gesendet, status = self.s.bis_status()
        self.assertEqual((status, len(gesendet)), (0, 1))
        nr = Tabelle(Tabelle(gesendet[0]).bytes(1)).zahl(1, "i")
        self.assertEqual(usf.anfrage(usf.GET_SERVER, nr, 1, usf.mit_vektor(usf.UUID_REGISTRY)), gesendet[0])

    def test_zerlegung_wie_google(self):
        for l in (1012, 1013, 1500, 6500):
            n = bytes(i * 13 & 255 for i in range(l))
            self.s.roh(3, n)
            gesendet, status = self.s.bis_status()
            self.assertEqual(status, 0)
            self.assertEqual(usf.zerlegen(n), gesendet, l)

    def test_registry(self):
        self.k.reg_setzen("/probe/a", eins=1, zwei="x y")
        self.k.reg_setzen("/probe/b")
        self.assertEqual(self.k.reg_lesen("/probe/a"), ({"eins": "1", "zwei": "x y"}, []))
        self.assertEqual(self.k.reg_lesen("/probe")[0], {})
        self.assertEqual(sorted(self.k.reg_lesen("/probe")[1]), ["a", "b"])
        with self.assertRaises(usf.UsfFehler) as e:
            self.k.reg_lesen("/fehlt")
        self.assertEqual(e.exception.nr, 7)

    def geladen_von_google(self, text, cdt, mlb=0):
        self.k.reg_setzen("/", reg_script="keins")
        self.k.reg_skript(text, cdt, mlb)
        return self.k.reg_lesen("/")[0]["reg_script"] != "keins"

    def test_filter_wie_google(self):
        ende = "+/\nreg_script=ja\n+/z\n"
        kopf = ["", "?+0x30000:0xFFFF0000\n", "?+0x33110\n", "?+0x33110 0x34100\n", "?-0x33110\n",
                "?-0x30000:0xFFFF0000\n", "?+0x33110\n?+0x34100\n", "?+0x30000:0xFFFF0000\n?-0x34000:0xFFFFF000\n",
                "?+0x33110\n&+1\n", "&+1 2\n", "&-1 2\n", "?+0x34100\n&-3\n", "?+0x34100\n?+0x33110\n"]
        texte = [k + ende for k in kopf] + [BEISPIEL]
        if os.path.isdir(SKRIPTE):
            texte += [t for _, t in usf.skripte([SKRIPTE])]
        treffer = 0
        for t in texte:
            for cdt in (0x30000, 0x31000, 0x32110, 0x33000, 0x33100, 0x33110, 0x34100, 0x35200, 0x40000):
                for mlb in (0, 1, 3):
                    soll = self.geladen_von_google(t, cdt, mlb)
                    self.assertEqual(usf.passt(t, cdt, mlb), soll, (t[:60], hex(cdt), mlb))
                    treffer += soll
        self.assertGreater(treffer, 50)

    @unittest.skipUnless(os.path.isdir(SKRIPTE), "Stock-Skripte fehlen")
    def test_laden_mit_werkzeug(self):
        """Ganzer Weg des Befehls „laden“ mit Googles oriole-Skripten, danach Knoten für Knoten vergleichen."""
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            self.assertEqual(usf.main(["laden", SKRIPTE, SKRIPTE + "/append", "--cdt", "0x34100"], self.s), 0, aus)
            self.assertEqual(usf.main(["reg", "/dev"], self.s), 0)
        with open(SKRIPTE + "/oriole_dvt.reg") as f:
            soll = lokal_lesen(usf.ohne_touch(f.read())[0])
        self.assertGreater(len(soll), 20)
        for knoten, werte in soll.items():
            ist = self.k.reg_lesen(knoten)[0]
            self.assertEqual({n: ist.get(n) for n in werte}, werte, knoten)
        self.assertEqual(self.k.reg_lesen("/dev/motionstate/0")[0], {"name": "Motion State"})
        self.assertNotIn("ftm5", self.k.reg_lesen("/dev")[1])
        self.assertNotIn("tbn", self.k.reg_lesen("/")[1])
        self.assertFalse(self.k.geladen())

    def test_startanfrage_ist_gueltig(self):
        for n in (usf.start(1, 200000000), usf.start(2, 10**9, 5, False, 3, -1, True, True, True), usf.start(3, 0)):
            self.s.roh(1, Tabelle(usf.anfrage(usf.START, 1, 9, n)).bytes(1))
            self.assertEqual(self.s.bis_status()[1], 0)
        self.s.roh(1, Tabelle(usf.anfrage(usf.START, 1, 9, b"\xff" * 24)).bytes(1))      # Gegenprobe
        self.assertEqual(self.s.bis_status()[1], 5)

    def test_sensorliste_leer(self):
        self.assertEqual(self.k.sensoren(), [])


if __name__ == "__main__":
    unittest.main()
