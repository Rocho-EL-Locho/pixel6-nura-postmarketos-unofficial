#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prüfungen für oriole-ohr auf einem eigenen D-Bus mit Ersatz für oriole-gespraech, oriole-sensoren und KWin."""
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import socket
import sys
import time
import unittest

from gi.repository import Gio, GLib

sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("oriole_ohr", os.path.dirname(os.path.abspath(__file__)) + "/oriole-ohr")
ohr = importlib.util.module_from_spec(importlib.util.spec_from_loader(lader.name, lader))
lader.exec_module(ohr)
FL = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
XML = """<node><interface name="org.oriole.Gespraech"><method name="Stand"><arg type="b" direction="out"/>
<arg type="b" direction="out"/><arg type="b" direction="out"/></method></interface><interface name="net.hadess.SensorProxy">
<method name="ClaimProximity"/><method name="ReleaseProximity"/><property name="ProximityNear" type="b" access="read"/></interface></node>"""


class Schirm:
    alle = []

    def __init__(self):
        self.s, self.kwin = socket.socketpair()
        self.zustand, self.offen = {6: ohr.AN}, True
        Schirm.alle.append(self)

    def stellen(self, modus):
        self.zustand[6] = modus

    def lesen(self):
        self.zustand[6] = self.s.recv(1)[0]

    def zu(self):
        self.offen = False
        self.s.close()
        self.kwin.close()


class Ohr(unittest.TestCase):
    def setUp(self):
        Schirm.alle.clear()
        bus = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
        bus.up()
        self.addCleanup(bus.stop)
        self.d, kunde = (Gio.DBusConnection.new_for_address_sync(bus.get_bus_address(), FL, None, None) for _ in "12")
        self.an, self.nah, self.ton = [], False, (False, False, False)
        for i, pfad in zip(Gio.DBusNodeInfo.new_for_xml(XML).interfaces, (ohr.GPFAD, ohr.SPFAD)):
            self.d.register_object(pfad, i, self.ruf, lambda *_: GLib.Variant("b", self.nah), None)
            Gio.bus_own_name_on_connection(self.d, i.name, 0, None, None)
        aus = contextlib.redirect_stdout(io.StringIO())
        aus.__enter__()
        self.addCleanup(aus.__exit__, None, None, None)
        self.o = ohr.Ohr(kunde, Schirm)
        self.laufen()

    def ruf(self, v, s, p, i, methode, a, r):
        if methode == "Stand":
            return r.return_value(GLib.Variant("(bbb)", self.ton))
        self.an.append(methode == "ClaimProximity")
        return r.return_value(None)

    def laufen(self, dauer=0.15):
        k, ende = GLib.MainContext.default(), time.monotonic() + dauer
        while time.monotonic() < ende:
            k.iteration(False) or time.sleep(0.002)

    def gespraech(self, ton, laut=False):
        self.ton = (ton, laut, False)
        self.d.emit_signal(None, ohr.GPFAD, ohr.GESPRAECH, "Geaendert", GLib.Variant("(bbb)", self.ton))
        self.laufen()

    def naeher(self, nah):
        self.nah = nah
        self.d.emit_signal(None, ohr.SPFAD, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                           GLib.Variant("(sa{sv}as)", (ohr.SENSOR, {"ProximityNear": GLib.Variant("b", nah)}, [])))
        self.laufen()

    def hell(self):
        return Schirm.alle[-1].zustand[6] == ohr.AN if Schirm.alle else True

    def test_gespraech_am_hoerer(self):
        self.naeher(True)                       # ohne Gespräch egal
        self.assertTrue(self.hell())
        self.nah = False
        self.gespraech(True)
        self.assertEqual(self.an, [True])
        for nah in (True, False, True, False):
            self.naeher(nah)
            self.assertEqual(self.hell(), not nah)
        self.gespraech(False)
        self.assertEqual(self.an, [True, False])
        self.assertFalse(Schirm.alle[-1].offen)

    def test_schon_nah_beim_waehlen(self):
        self.nah = True
        self.gespraech(True)
        self.assertFalse(self.hell())

    def test_freisprechen(self):
        self.gespraech(True)
        self.naeher(True)
        self.gespraech(True, laut=True)         # am Ohr auf Lautsprecher: sofort hell, Sensor aus
        self.assertTrue(self.hell())
        self.assertEqual(self.an, [True, False])
        self.gespraech(True)                    # zurück an den Hörer, noch nah
        self.assertEqual(self.an, [True, False, True])
        self.assertFalse(self.hell())

    def test_bluetooth(self):
        def ausgang(weg):
            self.d.emit_signal(None, ohr.GPFAD, ohr.GESPRAECH, "Ausgang", GLib.Variant("(s)", (weg,)))
        self.gespraech(True)
        self.naeher(True)
        ausgang("bluetooth")
        self.gespraech(True)                    # Ton wandert ins Headset: hell, Sensor aus
        self.assertTrue(self.hell())
        self.assertEqual(self.an, [True, False])
        ausgang("hoerer")
        self.gespraech(True)
        self.assertEqual(self.an, [True, False, True])
        self.assertFalse(self.hell())

    def test_auflegen_am_ohr(self):
        self.gespraech(True)
        self.naeher(True)
        self.gespraech(False)
        self.assertFalse(self.hell())           # Gegenüber legt auf: dunkel, bis das Ohr weg ist
        self.assertEqual(self.an, [True])
        self.naeher(False)
        self.assertTrue(self.hell())
        self.assertEqual(self.an, [True, False])
        self.assertIsNone(self.o.uhr)

    def test_nachlauf_endet(self):
        self.addCleanup(setattr, ohr, "NACHLAUF", ohr.NACHLAUF)
        ohr.NACHLAUF = 0
        self.gespraech(True)
        self.naeher(True)
        self.gespraech(False)
        self.laufen(1.3)                        # Sekundenwecker von GLib
        self.assertEqual(self.an, [True, False])
        self.assertIsNone(self.o.schirm)
        self.assertFalse(self.hell())

    def test_einschalttaste_am_ohr(self):
        self.gespraech(True)
        self.naeher(True)
        Schirm.alle[-1].kwin.send(bytes([ohr.AN]))
        self.laufen()
        self.assertFalse(self.o.dunkel)
        Schirm.alle[-1].kwin.send(bytes([ohr.AUS]))     # selbst wieder aus: „fern“ schaltet dann nicht ein
        self.laufen()
        self.naeher(False)
        self.assertFalse(self.hell())

    def test_kwin_weg(self):
        self.gespraech(True)
        self.naeher(True)
        Schirm.alle[-1].lesen = lambda: (_ for _ in ()).throw(OSError("weg"))
        Schirm.alle[-1].kwin.send(b"x")
        self.laufen()
        self.naeher(False)
        self.naeher(True)
        self.assertEqual(len(Schirm.alle), 2)           # neuer Anschluss
        self.assertFalse(self.hell())


if __name__ == "__main__":
    unittest.main()
