#!/usr/bin/env python3
"""Prüfungen für oriole-sensoren: ganzer Dienst auf einem eigenen D-Bus (dbus-daemon nötig) mit Ersatz-AoC und
Ersatz-polkit; mit USF_SERVER (abgleich/abgleich.sh) zusätzlich das Laden gegen Googles Server."""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
import unittest

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import licht  # noqa: E402
import test_usf  # noqa: E402
import usf  # noqa: E402
from flach import Bauer, Tabelle  # noqa: E402
from gi.repository import Gio, GLib  # noqa: E402

sys.dont_write_bytecode = True


def skript(datei):
    lader = importlib.machinery.SourceFileLoader(datei.replace("-", "_"), H + "/" + datei)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(lader.name, lader))
    lader.exec_module(m)
    return m


os_, vorgabe = skript("oriole-sensoren"), skript("oriole-helligkeit-vorgabe")

SKRIPT = "?+0x30000:0xFFFF0000\n+/dev/lsm6dsr/0\nbus_name=i3c0\n+/dev/ftm5/0\nbus_name=spi0\n"


class LageAoc(test_usf.FalscherAoc):
    """AoC-Ersatz mit Lage- (Typ 0x10, Nummer 54, Abo 7) und Lichtsensor (Typ 0x30, Nummer 39, Abo 8)."""

    def __init__(self, geladen=False):
        super().__init__()
        self.r, self.w = os.pipe()
        self.fd = [self.r]
        self.reg = {"/": {"loaded": "1"} if geladen else {}}
        self.skripte, self.an, self.gestartet = [], set(), None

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
            v = b.u32s([23, 39, 54])
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", v)])))
        elif typ == usf.SENSOR_INFO:
            v = b.text("Sensor")
            self.antwort(typ, nr, b.fertig(b.tabelle([(0, "o", v), (1, "i", {54: 0x10, 39: 0x30, 23: 3}[a.zahl(2, "i")])])))
        elif typ == usf.START:
            h = a.zahl(2, "i")
            self.an.add(h)
            self.gestartet = (h, nicht_wecken, t.zahl(0, "i"))
            self.antwort(typ, nr, usf.mit_zahl({54: 7, 39: 8, 23: 9}[h]))
        elif typ == usf.STOPP:
            self.an.discard(a.zahl(2, "i"))
            self.antwort(typ, nr)
        else:
            super().sende(n, nicht_wecken)

    def drehen(self, lage, abo=7, typ=0x10):
        self.post.append((1, usf.huelle(usf.MESSWERTE, struct.pack("<4IQf", 1, 1, abo, 1 << 26 | 1 << 16 | typ, 5, lage))))
        os.write(self.w, b".")

    def leuchten(self, lux):
        self.drehen(lux, abo=8, typ=0x30)

    def naehern(self, cm):
        self.drehen(cm, abo=9, typ=3)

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
        lage, licht, naehe = os_.Lage(k), os_.Licht(k), os_.Naehe(k)
        self.assertEqual((lage.suchen(), licht.suchen(), naehe.suchen()),
                         ("Lagesensor Nummer 54", "Lichtsensor Nummer 39", "Näherungssensor Nummer 23"))
        d = os_.Dienst(k, lage, licht, naehe)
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

    def lage(self, b, name="AccelerometerOrientation"):
        return self.ruf(b, "Get", os_.SCHNITTSTELLE, name,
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
            self.assertFalse(aoc.an)                    # ohne Anforderung läuft nichts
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
            self.assertEqual(aoc.an, {54})
            zwei.close_sync(None)                           # Kunde verschwindet ohne Abmelden
            self.warten(lambda: not aoc.an)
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

    def test_licht_und_lage_unabhaengig(self):
        aoc, aus = LageAoc(), io.StringIO()
        with contextlib.redirect_stdout(aus):
            d = self.dienst(aoc)
            b = self.verbindung()
            self.assertTrue(self.lage(b, "HasAmbientLight"))
            self.assertEqual(self.lage(b, "LightLevelUnit"), "lux")
            self.ruf(b, "ClaimLight")
            self.assertEqual(aoc.gestartet, (39, True, usf.BEI_AENDERUNG))
            with self.assertRaises(GLib.Error):             # noch kein Wert: Fehler statt 0 Lux (KWin würde abdunkeln)
                self.lage(b, "LightLevel")
            aoc.leuchten(8.4)
            self.warten(lambda: d.gesendet.get("LightLevel"))
            self.assertEqual(self.lage(b, "LightLevel"), 8.4)
            aoc.leuchten(9.5)                               # innerhalb der Schwellen
            self.ruf(b, "ClaimAccelerometer")
            self.assertEqual(aoc.an, {39, 54})
            aoc.drehen(3)
            self.warten(lambda: self.lage(b) == "left-up")
            self.assertEqual(self.lage(b, "LightLevel"), 8.4)
            aoc.leuchten(3000)                              # 2 s Vorlauf > 1 s Wartezeit: sofort gemeldet
            self.warten(lambda: self.lage(b, "LightLevel") == 3000)
            self.ruf(b, "ReleaseLight")
            self.assertEqual(aoc.an, {54})
            self.assertIsNone(d.sensoren["Light"].uhr)
            self.ruf(b, "ClaimLight")                       # neu eingeschaltet: alter Wert gilt nicht weiter
            with self.assertRaises(GLib.Error):
                self.lage(b, "LightLevel")
        self.assertIn("Lichtsensor an", aus.getvalue())

    def test_naeherung(self):
        import time
        aoc = LageAoc()
        with contextlib.redirect_stdout(io.StringIO()):
            self.dienst(aoc)
            b = self.verbindung()

            def nah():
                return self.lage(b, "ProximityNear")
            self.assertTrue(self.lage(b, "HasProximity"))
            self.assertFalse(nah())
            self.ruf(b, "ClaimProximity")
            self.assertEqual(aoc.gestartet, (23, True, usf.BEI_AENDERUNG))
            aoc.naehern(0)
            self.warten(nah)
            aoc.naehern(5)                                  # kurz weg: gilt noch nicht
            time.sleep(0.1)
            aoc.naehern(0)
            time.sleep(0.3)
            self.assertTrue(nah())
            start = time.monotonic()
            aoc.naehern(5)
            self.warten(lambda: not nah())
            self.assertGreater(time.monotonic() - start, 0.2)
            aoc.naehern(0)
            self.warten(nah)
            self.ruf(b, "ReleaseProximity")                 # aus: nächstes Gespräch beginnt mit „fern“
            self.assertFalse(aoc.an)
            self.assertFalse(nah())

    def test_sonnenmodus(self):
        aoc, aus = LageAoc(), io.StringIO()
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(aus):
            p = t + "/sonne"

            def stand():
                with open(p) as f:
                    return f.read()
            with open(p, "w") as f:
                f.write("-")
            self.addCleanup(setattr, os_, "SONNE", os_.SONNE)
            self.addCleanup(setattr, os_, "SONNE_ERNEUT", os_.SONNE_ERNEUT)
            os_.SONNE, os_.SONNE_ERNEUT = p, 0.3
            d = self.dienst(aoc)
            b = self.verbindung()
            self.ruf(b, "ClaimLight")
            aoc.leuchten(12000)                             # erster Wert gilt sofort
            self.warten(lambda: stand() == "3931")
            with open(p, "w") as f:                         # das Panel hat ihn beendet (Zeitgrenze)
                f.write("0")
            self.warten(lambda: stand() == "3931")          # später noch einmal versucht
            self.ruf(b, "ReleaseLight")                     # Display aus
            self.warten(lambda: stand() == "0")
            self.assertIsNone(d.sensoren["Light"].sonne_uhr)
            self.ruf(b, "ClaimLight")
            aoc.leuchten(9000)
            self.warten(lambda: d.gesendet.get("LightLevel"))
            self.assertEqual(stand(), "0")
        self.assertEqual(aus.getvalue().count("Sonnenmodus gewünscht"), 1)

    def test_getall_ohne_lichtwert(self):
        self.dienst(LageAoc())
        alle = self.ruf(self.verbindung(), "GetAll", os_.SCHNITTSTELLE, schnittstelle="org.freedesktop.DBus.Properties",
                        sig="(s)").unpack()[0]
        self.assertEqual(alle["AccelerometerOrientation"], "undefined")

    def test_ohne_berechtigung(self):
        aoc = LageAoc()
        self.dienst(aoc, erlaubt=False)
        with self.assertRaises(GLib.Error) as e:
            self.ruf(self.verbindung(), "ClaimAccelerometer")
        self.assertIn("AccessDenied", e.exception.message)
        self.assertFalse(aoc.an)

    def test_aoc_weg_beendet_den_dienst(self):
        aoc = LageAoc()
        d = self.dienst(aoc)

        def kaputt(_frist):
            raise usf.UsfFehler("Verbindung zum AoC verloren")
        aoc.lies = kaputt
        os.write(aoc.w, b".")
        self.warten(lambda: d.fehler)                       # systemd startet ihn dann neu


class Regler(unittest.TestCase):
    """licht.py gegen von Hand gerechnete Erwartungen aus AutomaticBrightnessController und HysteresisLevels."""

    def lauf(self, r, t, lux, dauer):
        """dauer Sekunden jede Sekunde (wie der Sensor) lux melden und dazwischen prüfen; liefert {Zeit: lux-Wechsel}."""
        wechsel, ende = [], t + dauer
        naechste = t
        while t < ende - 1e-9:
            alt = r.lux, r.gemeldet
            if t >= naechste - 1e-9:
                r.messwert(t, lux)
                naechste += 1
            else:
                r.pruefen(t)
            if (r.lux, r.gemeldet) != alt:
                wechsel.append((round(t, 2), round(r.lux, 6), round(r.gemeldet, 6)))
            t = round(t + 0.25, 2)
        return wechsel

    def test_schwellen(self):
        for lux, heller, dunkler in ((0, 10, 0), (8.4, 8.4 * 3.039, 8.4 * 0.39), (20, 20 * 1.527, 10), (3.9, 3.9 * 4.666, 3.9 * 0.334),
                                     (5000, 6100, 5000 * 0.717), (1, 11, 0)):
            h, d = licht.schwellen(lux)
            self.assertAlmostEqual(h, heller)
            self.assertAlmostEqual(d, dunkler)

    def test_heller_nach_einer_sekunde(self):
        r = licht.Umgebungslicht()
        self.assertEqual(self.lauf(r, 0, 10, 10), [(0, 10, 10)])
        self.assertEqual(self.lauf(r, 10, 1000, 5), [(11.0, 1000, 1000)])

    def test_dunkler_nach_vier_sekunden(self):
        r = licht.Umgebungslicht()
        self.lauf(r, 0, 1000, 10)
        # langsames Mittel unter der Schwelle 1000 * 0,620 schon nach gut 1 s, maßgeblich ist die Wartezeit
        self.assertEqual(self.lauf(r, 10, 10, 8), [(14.0, 10, 10)])

    def test_sonnenstufe(self):
        self.assertEqual([licht.sonnenstufe(x) for x in (None, 0, 9999)], [0, 0, 0])
        self.assertEqual(licht.sonnenstufe(10000), round(2048 + 200 / 250 * 2047))      # 750 Nits
        self.assertEqual([licht.sonnenstufe(x) for x in (14000, 20000, 1e6)], [4095] * 3)   # höchstens 800 Nits

    def test_kurzer_schatten_zaehlt_nicht(self):
        r = licht.Umgebungslicht()
        self.lauf(r, 0, 1000, 10)
        self.assertEqual(self.lauf(r, 10, 10, 3), [])
        self.assertEqual(self.lauf(r, 13, 1000, 10), [])

    def test_vorlauf_meldet_frueher_und_nimmt_zurueck(self):
        r = licht.Umgebungslicht(2.0)
        self.lauf(r, 0, 1000, 10)
        self.assertEqual(self.lauf(r, 10, 10, 3), [(12.0, 1000, 10)])       # 2 s vor dem Wechsel angekündigt
        self.assertEqual(self.lauf(r, 13, 1000, 3), [(13.0, 1000, 1000)])   # Wechsel ausgefallen
        self.assertEqual(self.lauf(r, 16, 10, 5), [(18.0, 1000, 10), (20.0, 10, 10)])

    def test_nur_aenderungen_vom_sensor(self):
        r = licht.Umgebungslicht()
        self.assertIsNone(r.messwert(0, 100))               # ruhig: kein Wecker nötig
        self.assertEqual(r.messwert(60, 5), licht.TAKT)     # eine einzige Probe, danach nichts mehr
        t = 60
        while r.lux == 100:
            t += licht.TAKT
            warte = r.pruefen(t)
        self.assertEqual((t, r.lux, warte), (64, 5, None))


class Vorgabe(unittest.TestCase):
    def test_kurve(self):
        k = vorgabe.kurve()
        self.assertEqual(k[0], [0, round((4 + 3.139054775 / 498 * 2043 - 1) / 2046, 4)])
        self.assertEqual(k[-1], [6417, 1.0])                # 500 Nits zwischen 5000 und 10000 Lux
        self.assertEqual(k, sorted(k))
        self.assertEqual(sorted({h for _, h in k}), [h for _, h in k])      # streng steigend, sonst streicht KWin Punkte

    def test_eintragen(self):
        with tempfile.TemporaryDirectory() as d:
            p = d + "/k.json"

            def schreiben(**o):
                with open(p, "w") as f:
                    json.dump([{"name": "outputs", "data": [dict(connectorName="DSI-1", brightness=0.04, **o),
                                                            {"connectorName": "DP-1"}]}, {"name": "setups", "data": []}], f)

            def lesen():
                with open(p) as f:
                    return json.load(f)[0]["data"]
            for alt in ({"autoBrightnessCurve": [[0, 1]], "automaticBrightness": False}, {}):
                schreiben(**alt)
                os.chmod(p, 0o600)
                self.assertTrue(vorgabe.eintragen(p))
                a, b = lesen()
                self.assertEqual((a["autoBrightnessCurve"], a["automaticBrightness"], a["brightness"]), (vorgabe.kurve(), True, 0.04))
                self.assertEqual(b, {"connectorName": "DP-1"})
                self.assertEqual(os.stat(p).st_mode & 0o777, 0o600)
                self.assertFalse(vorgabe.eintragen(p))      # beim zweiten Mal nichts zu tun
            schreiben(autoBrightnessCurve=[[0, 0.2], [100, 1]], automaticBrightness=False)
            self.assertFalse(vorgabe.eintragen(p))          # gelernte Kurve und Wahl des Nutzers bleiben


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
