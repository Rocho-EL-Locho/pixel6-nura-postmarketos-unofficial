#!/usr/bin/env python3
"""Prüfungen für oriole-sensoren: ganzer Dienst auf einem eigenen D-Bus (dbus-daemon nötig) mit Ersatz-AoC und
Ersatz-polkit; mit USF_SERVER (abgleich/abgleich.sh) zusätzlich das Laden gegen Googles Server."""
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import struct
import subprocess
import sys
import tempfile
import threading
import unittest

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import test_usf  # noqa: E402
import usf  # noqa: E402
from flach import Bauer, Tabelle  # noqa: E402
from gi.repository import Gio, GLib  # noqa: E402

lader = importlib.machinery.SourceFileLoader("oriole_sensoren", H + "/oriole-sensoren")
spec = importlib.util.spec_from_loader("oriole_sensoren", lader)
os_ = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
lader.exec_module(os_)

SKRIPT = "?+0x30000:0xFFFF0000\n+/dev/lsm6dsr/0\nbus_name=i3c0\n+/dev/ftm5/0\nbus_name=spi0\n"


class LageAoc(test_usf.FalscherAoc):
    """AoC-Ersatz mit Lagesensor (Typ 0x10, Nummer 54); drehen(n) schickt eine Meldung wie der echte."""

    def __init__(self, geladen=False):
        super().__init__()
        self.r, self.w = os.pipe()
        self.fd = [self.r]
        self.reg = {"/": {"loaded": "1"} if geladen else {}}
        self.skripte, self.laeuft = [], False

    def antwort(self, *a, **k):
        super().antwort(*a, **k)
        os.write(self.w, b".")

    def sende(self, n, nicht_wecken=False):
        a = Tabelle(Tabelle(n).bytes(1))
        typ, nr, t = a.zahl(0, "i"), a.zahl(1, "i"), Tabelle(a.bytes(3)) if a.bytes(3) else None
        b = Bauer()
        if typ == usf.REG_LESEN:
            p = [b.tabelle([(0, "o", b.text(x)), (1, "o", b.text(y))]) for x, y in self.reg.get(t.text(0), {}).items()]
            v = b.verweise(p) if p else None
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", v)])))
        elif typ == usf.REG_SETZEN:
            self.reg.setdefault(t.text(0), {}).update({p.text(0): p.text(1) for p in t.tabellen(1)})
            self.antwort(typ, nr)
        elif typ == usf.REG_SKRIPT:
            self.skripte.append(t.text(0))
            self.antwort(typ, nr)
        elif typ == usf.SENSOR_LISTE:
            v = b.u32s([54])
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", v)])))
        elif typ == usf.SENSOR_INFO:
            v = b.text("Device Orientation")
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", v), (1, "i", 0x10)])))
        elif typ == usf.START:
            self.laeuft, self.gestartet = True, (a.zahl(2, "i"), nicht_wecken, t.zahl(0, "i"))
            self.antwort(typ, nr, usf.mit_zahl(7))
        elif typ == usf.STOPP:
            self.laeuft = False
            self.antwort(typ, nr)
        else:
            super().sende(n, nicht_wecken)

    def drehen(self, lage, abo=7):
        self.post.append((1, usf.huelle(usf.MESSWERTE, struct.pack("<4IQf", 1, 1, abo, 1 << 26 | 1 << 16 | 0x10, 5, lage))))
        os.write(self.w, b".")

    def lies(self, frist):
        aus = super().lies(frist)
        if aus and not self.post:
            os.set_blocking(self.r, False)
            with contextlib.suppress(BlockingIOError):
                os.read(self.r, 65536)
        return aus


POLKIT = """
import sys
from gi.repository import Gio, GLib
x = Gio.DBusNodeInfo.new_for_xml('''<node><interface name="org.freedesktop.PolicyKit1.Authority">
<method name="CheckAuthorization"><arg type="(sa{sv})" direction="in"/><arg type="s" direction="in"/>
<arg type="a{ss}" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/>
<arg type="(bba{ss})" direction="out"/></method></interface></node>''')
def ruf(b, s, p, i, m, w, r):
    r.return_value(GLib.Variant('((bba{ss}))', ((sys.argv[1] == 'ja' and w.unpack()[1] == 'net.hadess.SensorProxy.claim-sensor', False, {}),)))
b = Gio.bus_get_sync(Gio.BusType.SYSTEM)
b.register_object('/org/freedesktop/PolicyKit1/Authority', x.interfaces[0], ruf, None, None)
Gio.bus_own_name_on_connection(b, 'org.freedesktop.PolicyKit1', 0, lambda *_: print('da', flush=True), None)
GLib.MainLoop().run()
"""


class AmBus(unittest.TestCase):
    def setUp(self):
        self.bus = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
        self.bus.up()
        self.addCleanup(self.bus.stop)
        self.adresse = self.bus.get_bus_address()

    def dienst(self, aoc, erlaubt=True):
        umgebung = dict(os.environ, DBUS_SYSTEM_BUS_ADDRESS=self.adresse)
        p = subprocess.Popen([sys.executable, "-c", POLKIT, "ja" if erlaubt else "nein"], env=umgebung, stdout=subprocess.PIPE)
        self.addCleanup(lambda: (p.kill(), p.communicate()))
        self.assertEqual(p.stdout.readline(), b"da\n")
        k = usf.Klient(aoc)
        d = os_.Dienst(k, os_.Sensor(k, os_.sensor_finden(k, os_.T_LAGE), os_.T_LAGE, 200_000_000))
        d.starten(self.verbindung())
        f = threading.Thread(target=d.schleife.run, daemon=True)
        f.start()
        self.addCleanup(lambda: (d.schleife.quit(), f.join(5)))
        return d

    def verbindung(self):
        fl = Gio.DBusConnectionFlags
        return Gio.DBusConnection.new_for_address_sync(
            self.adresse, fl.AUTHENTICATION_CLIENT | fl.MESSAGE_BUS_CONNECTION, None, None)

    def ruf(self, b, methode, *a, schnittstelle=os_.SCHNITTSTELLE, sig=None):
        return b.call_sync(os_.NAME, os_.PFAD, schnittstelle, methode, GLib.Variant(sig, a) if sig else None, None,
                           Gio.DBusCallFlags.NONE, 5000, None)

    def lage(self, b):
        return self.ruf(b, "Get", os_.SCHNITTSTELLE, "AccelerometerOrientation",
                        schnittstelle="org.freedesktop.DBus.Properties", sig="(ss)").unpack()[0]

    def warten(self, bedingung):
        import time
        ende = time.monotonic() + 5
        while not bedingung():
            self.assertLess(time.monotonic(), ende, "Zeitablauf")
            time.sleep(0.01)

    def test_drehung_kommt_an(self):
        aoc, aus = LageAoc(), io.StringIO()
        with contextlib.redirect_stdout(aus):
            self.dienst(aoc)
            eins, zwei = self.verbindung(), self.verbindung()
            self.assertEqual(self.lage(eins), "undefined")
            self.assertFalse(aoc.laeuft)                    # ohne Anforderung läuft nichts
            self.ruf(eins, "ClaimAccelerometer")
            self.ruf(eins, "ClaimAccelerometer")            # doppelt zählt einmal
            self.assertEqual(aoc.gestartet, (54, True, usf.BEI_AENDERUNG))
            for n, soll in ((1, "right-up"), (3, "left-up"), (2, "bottom-up"), (0, "normal")):
                aoc.drehen(n)
                self.warten(lambda: self.lage(eins) == soll)
            aoc.drehen(1, abo=99)                           # fremdes Abo
            aoc.drehen(9)                                   # unbekannter Wert
            self.ruf(zwei, "ClaimAccelerometer")
            self.assertEqual(self.lage(eins), "normal")
            self.ruf(eins, "ReleaseAccelerometer")
            self.assertTrue(aoc.laeuft)
            zwei.close_sync(None)                           # Kunde verschwindet ohne Abmelden
            self.warten(lambda: not aoc.laeuft)
            self.ruf(eins, "ReleaseAccelerometer")          # mehrfaches Freigeben schadet nicht

    def test_meldet_bereit_erst_mit_busnamen(self):
        import socket
        with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.bind(d + "/notify")
            s.settimeout(5)
            os.environ["NOTIFY_SOCKET"] = d + "/notify"
            self.addCleanup(os.environ.pop, "NOTIFY_SOCKET", None)
            self.dienst(LageAoc())
            self.assertEqual(s.recv(64), b"READY=1")
            self.assertEqual(self.lage(self.verbindung()), "undefined")

    def test_signal_nur_an_kunden(self):
        aoc, gehoert = LageAoc(), {"kunde": [], "fremd": []}
        kontext = GLib.MainContext.new()
        with contextlib.redirect_stdout(io.StringIO()):
            self.dienst(aoc)
            kontext.push_thread_default()
            self.addCleanup(kontext.pop_thread_default)
            b = {n: self.verbindung() for n in gehoert}
            for n in gehoert:
                b[n].signal_subscribe(None, "org.freedesktop.DBus.Properties", "PropertiesChanged", os_.PFAD, None, 0,
                                      lambda *a, n=n: gehoert[n].append(a[5].unpack()))
            self.ruf(b["kunde"], "ClaimAccelerometer")
            aoc.drehen(3)
            self.warten(lambda: kontext.iteration(False) or gehoert["kunde"])
            for _ in range(20):
                kontext.iteration(False)
        self.assertEqual(gehoert, {"kunde": [(os_.SCHNITTSTELLE, {"AccelerometerOrientation": "left-up"}, [])], "fremd": []})

    def test_ohne_berechtigung(self):
        aoc = LageAoc()
        self.dienst(aoc, erlaubt=False)
        with self.assertRaises(GLib.Error) as e:
            self.ruf(self.verbindung(), "ClaimAccelerometer")
        self.assertIn("AccessDenied", e.exception.message)
        self.assertFalse(aoc.laeuft)

    def test_aoc_weg_beendet_den_dienst(self):
        aoc = LageAoc()
        d = self.dienst(aoc)

        def kaputt(_frist):
            raise usf.UsfFehler("Verbindung zum AoC verloren")
        aoc.lies = kaputt
        os.write(aoc.w, b".")
        self.warten(lambda: d.fehler)                       # systemd startet ihn dann neu


class Laden(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        for n, t in (("registry/a.reg", SKRIPT), ("registry/b.reg", "?+0x99999\n+/dev/falsch\n"),
                     ("registry/append/c.reg", "+/dev/motionstate/0\nname=x\n"), ("kal/d.reg", "+/fac_cal/dev/x\na=1\n")):
            os.makedirs(os.path.dirname(os.path.join(self.d.name, n)), exist_ok=True)
            with open(os.path.join(self.d.name, n), "w") as f:
                f.write(t)
        alt = usf.geraetekennung
        usf.geraetekennung = lambda: (0x36100, 0)
        self.addCleanup(setattr, usf, "geraetekennung", alt)

    def laden(self, aoc, **k):
        with contextlib.redirect_stdout(io.StringIO()):
            return os_.registry_laden(usf.Klient(aoc), self.d.name + "/registry", self.d.name + "/kal", **k)

    def test_reihenfolge_und_touch(self):
        aoc = LageAoc()
        self.assertTrue(self.laden(aoc))
        self.assertEqual([s.split("+/")[1].split("\n")[0] for s in aoc.skripte], ["dev/lsm6dsr/0", "dev/motionstate/0", "fac_cal/dev/x"])
        self.assertNotIn("ftm5", "".join(aoc.skripte))
        self.assertEqual(aoc.reg["/"]["loaded"], "1")

    def test_schon_geladen(self):
        aoc = LageAoc(geladen=True)
        self.assertTrue(self.laden(aoc))
        self.assertEqual(aoc.skripte, [])

    def test_ohne_skripte_nur_die_marke(self):
        aoc, gewartet = LageAoc(), []
        os.unlink(self.d.name + "/registry/a.reg")
        os.unlink(self.d.name + "/registry/append/c.reg")
        self.assertFalse(self.laden(aoc, warte=gewartet.append))
        self.assertEqual((aoc.skripte, gewartet, aoc.reg["/"]["loaded"]), ([], [30], "1"))

    @unittest.skipUnless(os.environ.get("USF_SERVER") and os.path.isdir(test_usf.SKRIPTE), "nur mit abgleich.sh")
    def test_gegen_google(self):
        s = test_usf.Server()
        self.addCleanup(s.ende)
        k = usf.Klient(s)
        # Googles Bibliothek hängt am Rechner, sobald loaded gesetzt ist (Startstufen fehlen) – nur das Laden prüfen
        setzen, k.reg_setzen = k.reg_setzen, lambda *a, **w: None
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            self.assertTrue(os_.registry_laden(k, test_usf.SKRIPTE, self.d.name + "/kal"))
        self.assertIn("3 Skripte", aus.getvalue())
        self.assertEqual(k.reg_lesen("/dev/lsm6dsr/0")[0]["bus_name"], "i3c0")
        self.assertEqual(k.reg_lesen("/fac_cal/dev/x")[0], {"a": "1"})


if __name__ == "__main__":
    unittest.main()
