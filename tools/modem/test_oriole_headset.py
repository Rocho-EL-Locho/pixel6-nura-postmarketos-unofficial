#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prüfungen für oriole-headset und die Bluetooth-Seite von gespraech.py auf einem eigenen D-Bus.

ModemManager, BlueZ, Mixer, Sprachmodul, Tonkanäle und die Sprachverbindung sind nachgebaut, das Headset ist das andere Ende eines
Socketpaars und spricht echte AT-Befehle. Beide Dienste laufen unverändert und reden über D-Bus miteinander.
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import socket
import sys
import tempfile
import time
import types
import unittest

from gi.repository import Gio, GLib, GLibUnix

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))


def laden(name, datei):
    lader = importlib.machinery.SourceFileLoader(name, HIER + "/" + datei)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, lader))
    lader.exec_module(m)
    return m


hs, gs = laden("oriole_headset", "oriole-headset"), laden("gespraech", "gespraech.py")
gs.Gio, gs.GLib, gs.GLibUnix = Gio, GLib, GLibUnix
FL = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
MODEM, GERAET = hs.MMPFAD + "/Modem/0", "/org/bluez/hci0/dev_AA"
MMXML = """<node><interface name="org.freedesktop.DBus.ObjectManager"><method name="GetManagedObjects">
<arg type="a{oa{sa{sv}}}" direction="out"/></method></interface><interface name="org.freedesktop.ModemManager1.Modem.Voice">
<method name="CreateCall"><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method></interface>
<interface name="org.freedesktop.ModemManager1.Call"><method name="Start"/><method name="Accept"/><method name="Hangup"/>
<method name="SendDtmf"><arg type="s" direction="in"/></method><property name="State" type="i" access="read"/></interface>
<interface name="org.bluez.ProfileManager1"><method name="RegisterProfile"><arg type="o" direction="in"/><arg type="s" direction="in"/>
<arg type="a{sv}" direction="in"/></method></interface></node>"""


class Sprache:
    """SCO-Ersatz; klappt[Codec] legt fest, ob der Aufbau gelingt"""
    klappt, alle = {}, []

    def __init__(self, nummer, lokal, fern, codec, fertig, weg):
        self.codec, self.weg, self.offen, self.adressen = codec, weg, True, (nummer, lokal, fern)
        Sprache.alle.append(self)
        GLib.timeout_add(5, lambda: self.offen and fertig(Sprache.klappt.get(codec, True)) and False)

    def zu(self):
        self.offen = False


class Kanal:
    offen = []

    def __init__(self, geraet, aufnahme):
        Kanal.offen.append(self)
        self.geraet = geraet
        Pruefung.verlauf.append("auf %d" % geraet)

    def zu(self):
        Kanal.offen.remove(self)
        Pruefung.verlauf.append("zu %d" % self.geraet)


class Modul:
    def einstellen(self, geraet, rate, stufe):
        Pruefung.abstimmung.append((geraet, rate, stufe))

    def stufe(self, n):
        Pruefung.abstimmung.append(n)


class Pruefung(unittest.TestCase):
    verlauf, abstimmung = [], []

    def setUp(self):
        for liste in (Sprache.alle, Kanal.offen, Pruefung.verlauf, Pruefung.abstimmung):
            liste.clear()
        Sprache.klappt = {}
        self.mixer = {}

        def mixer(name, wert=None):
            alt = self.mixer.get(name, "vorher")
            if wert is not None:
                self.mixer[name] = str(wert)
                Pruefung.verlauf.append("%s=%s" % (name, wert))
            return alt
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        gs.mixer, gs.Kanal, gs.VORHER, gs.STUFEN_DATEI = mixer, Kanal, ordner.name + "/vorher", ordner.name + "/stufen"
        gs.sprache = types.SimpleNamespace(Sprachmodul=Modul, HOERER=0, LAUTSPRECHER=32, BLUETOOTH=67, BLUETOOTH_NREC=68)
        gs.Tasten = lambda gedrueckt, e=None: types.SimpleNamespace(zu=lambda: None)
        gs.NACH_AUFBAU = 10
        hs.KLINGELN, hs.AUSHANDELN = 400, 500
        bus = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
        bus.up()
        self.addCleanup(bus.stop)
        self.mm, a, b, self.k = (Gio.DBusConnection.new_for_address_sync(bus.get_bus_address(), FL, None, None) for _ in „<PIN>“)
        self.rufe, self.objekte = [], {MODEM: {"": {"State": ("i", 8), "SignalQuality": ("(ub)", (70, True)), "OwnNumbers": ("as", ["+49111"])},
                                              ".Modem3gpp": {"RegistrationState": ("u", 1), "OperatorName": ("s", "Telekom.de")}}}
        i = {x.name: x for x in Gio.DBusNodeInfo.new_for_xml(MMXML).interfaces}
        self.arten = i
        for p, art in ((hs.MMPFAD, hs.OM), (MODEM, hs.MM + ".Modem.Voice"), ("/", hs.OM), ("/org/bluez", "org.bluez.ProfileManager1")):
            self.mm.register_object(p, i[art], self.ruf, None, None)
        for n in (hs.MM, hs.BLUEZ):
            Gio.bus_own_name_on_connection(self.mm, n, 0, None, None)
        aus = contextlib.redirect_stdout(io.StringIO())
        self.ausgabe = aus.__enter__()
        self.addCleanup(aus.__exit__, None, None, None)
        self.anzeige = []
        self.k.signal_subscribe(None, gs.NAME, None, gs.PFAD, None, 0, lambda c, s, p, i, n, a: self.anzeige.append((n, *a.unpack())))
        self.h = hs.Dienst(a, Sprache)
        Gio.bus_own_name_on_connection(a, hs.NAME, 0, None, None)
        self.g = gs.Dienst(b)
        Gio.bus_own_name_on_connection(b, gs.NAME, 0, None, None)
        self.hf = None
        self.laufen(0.2)

    def tearDown(self):
        self.h.beenden()
        if self.hf:
            self.hf.close()
        self.laufen(0.05)

    def laufen(self, dauer=0.15):
        k, ende = GLib.MainContext.default(), time.monotonic() + dauer
        while time.monotonic() < ende:
            k.iteration(False) or time.sleep(0.002)

    @staticmethod
    def werte(o, vorsatz):
        return {hs.MM + vorsatz + k: {n: GLib.Variant(*w) for n, w in e.items()} for k, e in o.items()}

    def ruf(self, v, s, p, i, methode, a, r):
        if methode == "GetManagedObjects":
            if p == "/":
                ad = lambda x: {"Address": GLib.Variant("s", x), "Alias": GLib.Variant("s", "Auto")}
                o = {"/org/bluez/hci0": {"org.bluez.Adapter1": ad("00:11:22:33:44:55")}, GERAET: {"org.bluez.Device1": ad("00:11:22:33:44:55")}}
            else:
                o = {q: self.werte(w, ".Modem" if q == MODEM else ".Call") for q, w in self.objekte.items()}
            return r.return_value(GLib.Variant("(a{oa{sa{sv}}})", (o,)))
        self.rufe.append((methode, *a.unpack()))
        if methode == "CreateCall":
            return r.return_value(GLib.Variant("(o)", (self.anruf(8 + len([x for x in self.objekte if "Call" in x]) + 1, 0, 2, a.unpack()[0]["number"]),)))
        return r.return_value(None)

    # --- Modem
    def anruf(self, nr, zustand, richtung, nummer):
        p = hs.MMPFAD + "/Call/%d" % nr
        self.objekte[p] = {"": {"State": ("i", zustand), "Direction": ("i", richtung), "Number": ("s", nummer)}}
        self.mm.register_object(p, self.arten[hs.MM + ".Call"], self.ruf, lambda v, s, p, i, n: GLib.Variant("i", 0), None)
        self.mm.emit_signal(None, hs.MMPFAD, hs.OM, "InterfacesAdded", GLib.Variant("(oa{sa{sv}})", (p, self.werte(self.objekte[p], ".Call"))))
        if zustand:
            self.stand(p, zustand)
        return p

    def stand(self, p, neu):
        self.mm.emit_signal(None, p, hs.PROPS, "PropertiesChanged", GLib.Variant("(sa{sv}as)", (hs.MM + ".Call", {
            "State": GLib.Variant("i", neu)}, [])))
        self.mm.emit_signal(None, p, hs.MM + ".Call", "StateChanged", GLib.Variant("(iiu)", (0, neu, 0)))
        self.laufen()

    # --- Headset
    def verbinden(self, hf=0x80 | 0x10, codecs="1,2", sdp=0x20):
        self.hf, seite = socket.socketpair()
        self.hf.setblocking(False)
        fds = Gio.UnixFDList.new()
        n = fds.append(seite.fileno())
        self.mm.call_with_unix_fd_list(self.h.v.get_unique_name(), hs.PROFIL, "org.bluez.Profile1", "NewConnection", GLib.Variant(
            "(oha{sv})", (GERAET, n, {"Features": GLib.Variant("q", sdp)})), None, 0, -1, fds, None, None)
        self.laufen()
        seite.close()
        self.sagen("AT+BRSF=%d" % hf)
        if hf & 0x80:
            self.sagen("AT+BAC=" + codecs)
        self.sagen("AT+CIND=?")
        self.start = self.sagen("AT+CIND?")
        self.sagen("AT+CMER=3,0,0,1")
        self.sagen("AT+CLIP=1")

    def hoeren(self):
        self.laufen(0.06)
        try:
            return [z for z in self.hf.recv(4096).decode().split("\r\n") if z]
        except BlockingIOError:
            return []

    def sagen(self, befehl):
        self.hf.send(befehl.encode() + b"\r")
        return self.hoeren()

    def zustimmen(self, codec):
        """Codec bestätigen und Aufbau abwarten"""
        self.assertIn("+BCS: %d" % codec, self.hoeren())
        self.assertEqual(self.sagen("AT+BCS=%d" % codec), ["OK"])
        self.laufen()

    def am_headset(self):
        return self.mixer.get("BT_RX Mixer EP5") == "1" and self.mixer.get("TDM_0_RX Mixer EP5") == "0"

    # --- AT-Befehle
    def test_aufbau(self):
        self.verbinden()
        akku = hs.Telefon().akku()
        self.assertEqual(self.start, ["+CIND: 0,0,1,4,0,%d,0" % akku, "OK"])
        self.assertIs(self.h.aktiv.f.steht, True)
        self.assertTrue(self.g.headset)
        self.assertEqual(self.sagen("AT+COPS?"), ['+COPS: 0,0,"Telekom.de"', "OK"])
        self.assertEqual(self.sagen("AT+CNUM"), ['+CNUM: ,"+49111",145,,4', "OK"])
        self.assertEqual(self.sagen("AT+BIND?"), ["+BIND: 1,1", "+BIND: 2,1", "OK"])
        self.assertEqual(self.sagen("AT+CHLD=?"), ["+CHLD: (0,1)", "OK"])

    def test_unsinn(self):
        self.verbinden()
        for b in ("AT+XAPL=1,2", "AT+VGS=", "AT+VGS", "AT+BRSF=x", "ATD>1;", "AT", "X", "AT+CHLD=3", "AT+VTS=ab", "AT+CLIP=?", "ATA", "AT+BLDN"):
            self.assertEqual(self.sagen(b), ["ERROR"], b)
        self.sagen("AT+CMEE=1")
        self.assertEqual(self.sagen("AT+XAPL=1,2"), ["+CME ERROR: 4"])
        self.hf.send(b"A" * 5000)
        self.laufen()
        self.assertEqual(self.sagen("AT+CLCC"), ["OK"])
        self.hf.send(b"AT+CL")                  # Befehl in zwei Stücken, zwei in einem
        self.laufen(0.05)
        self.assertEqual(self.sagen("CC\rAT+COPS=3,0"), ["OK", "OK"])

    def test_kommender_anruf(self):
        self.verbinden()
        p = self.anruf(1, 3, 1, "+49222")
        self.assertEqual(self.hoeren(), ["+CIEV: 2,1", "RING", '+CLIP: "+49222",145'])
        self.laufen(0.3)
        self.assertEqual(self.hoeren(), ["RING", '+CLIP: "+49222",145'])
        self.assertEqual(self.sagen("AT+CLCC"), ['+CLCC: 1,1,4,0,0,"+49222",145', "OK"])
        self.assertEqual(Kanal.offen, [])       # vor dem Annehmen kein Ton
        self.assertIn("OK", self.sagen("ATA"))
        self.assertIn(("Accept",), self.rufe)
        self.stand(p, 4)
        z = self.hoeren()
        self.assertEqual([x for x in z if x != "RING" and "CLIP" not in x], ["+CIEV: 1,1", "+CIEV: 2,0", "+BCS: 2"])
        self.sagen("AT+BCS=2")
        self.laufen()
        self.assertTrue(self.am_headset())
        self.assertEqual(self.mixer["BT Mode"], "ESCO")
        self.assertEqual(self.mixer["BT_RX Sample Rate"], "SR_16K")
        self.assertEqual(Pruefung.abstimmung[-1], (68, 16000, 6))
        self.assertEqual(len(Kanal.offen), 2)
        self.assertEqual(Sprache.alle[-1].adressen, (0, "00:11:22:33:44:55", "00:11:22:33:44:55"))
        self.assertIn(("Ausgang", "bluetooth"), self.anzeige)
        self.stand(p, 7)
        self.assertEqual(self.hoeren(), ["+CIEV: 1,0"])
        self.assertFalse(Sprache.alle[-1].offen)
        self.assertEqual(Kanal.offen, [])
        self.assertEqual(set(self.mixer.values()) - {"0"}, {"vorher"})      # alles zurückgestellt

    def test_ablehnen_und_auflegen(self):
        self.verbinden()
        p = self.anruf(1, 3, 1, "0222")
        self.sagen("AT+CHUP")
        self.assertIn(("Hangup",), self.rufe)
        self.stand(p, 7)
        self.assertIn("+CIEV: 2,0", self.hoeren())
        self.laufen(0.5)
        self.assertEqual(self.hoeren(), [])     # klingelt nicht weiter

    def test_waehlen(self):
        self.verbinden()
        self.assertEqual(self.sagen("ATD0 222-33;"), ["OK"])
        self.assertIn(("CreateCall", {"number": "022233"}), self.rufe)
        self.assertIn(("Start",), self.rufe)
        p = hs.MMPFAD + "/Call/9"
        self.assertEqual(self.sagen("AT+CLCC"), ["OK"])         # angelegt, noch nicht gewählt
        self.stand(p, 1)
        self.assertEqual(self.hoeren(), ["+CIEV: 2,2", "+BCS: 2"])     # Ton schon beim Wählen, wie Android
        self.assertEqual(self.sagen("AT+BCS=2"), ["OK"])
        self.stand(p, 2)
        self.assertIn("+CIEV: 2,3", self.hoeren())
        self.assertEqual(self.sagen("AT+CLCC")[0], '+CLCC: 1,0,3,0,0,"022233",129')
        self.assertEqual(self.sagen("ATD123;"), ["ERROR"])      # schon ein Anruf da
        self.stand(p, 4)
        self.sagen("AT+VTS=5")
        self.assertIn(("SendDtmf", "5"), self.rufe)
        self.stand(p, 7)
        self.hoeren()
        self.rufe.clear()
        self.assertEqual(self.sagen("AT+BLDN"), ["OK"])
        self.assertIn(("CreateCall", {"number": "022233"}), self.rufe)

    def test_abgeschaltete_anzeigen(self):
        self.verbinden()
        self.sagen("AT+BIA=0,0,0,0,0,0,0")
        self.mm.emit_signal(None, MODEM, hs.PROPS, "PropertiesChanged", GLib.Variant("(sa{sv}as)", (hs.MM + ".Modem", {
            "SignalQuality": GLib.Variant("(ub)", (10, True))}, [])))
        self.laufen()
        self.assertEqual(self.hoeren(), [])
        self.anruf(1, 3, 1, "0222")
        self.assertIn("+CIEV: 2,1", self.hoeren())              # Anrufe immer

    # --- Ton
    def gespraech(self):
        p = self.anruf(1, 4, 1, "0222")
        self.laufen()
        return p

    def test_schmalband(self):
        self.verbinden(hf=0)
        self.gespraech()
        self.assertNotIn("+BCS: 1", self.hoeren())
        self.assertEqual((self.mixer["BT Mode"], self.mixer["BT_TX Sample Rate"]), ("SCO", "SR_8K"))

    def test_breitband_nur_wenn_ueberall_angegeben(self):
        self.verbinden(sdp=0)
        self.gespraech()
        self.zustimmen(1)
        self.assertEqual(self.mixer["BT Mode"], "SCO")

    def test_rueckfall_auf_schmalband(self):
        Sprache.klappt = {hs.MSBC: False}
        self.verbinden()
        self.gespraech()
        self.assertIn("+BCS: 2", self.hoeren())
        self.assertEqual(self.sagen("AT+BCS=2"), ["OK", "+BCS: 1"])
        self.assertEqual(self.sagen("AT+BCS=1"), ["OK"])
        self.laufen()
        self.assertEqual(self.mixer["BT Mode"], "SCO")
        self.assertTrue(self.am_headset())

    def test_kein_ton_dann_am_handy(self):
        Sprache.klappt = {hs.MSBC: False, hs.CVSD: False}
        self.verbinden()
        self.gespraech()
        self.assertIn("+BCS: 2", self.hoeren())
        self.assertEqual(self.sagen("AT+BCS=2"), ["OK", "+BCS: 1"])
        self.assertEqual(self.sagen("AT+BCS=1"), ["OK"])
        self.laufen()
        self.assertFalse(self.am_headset())
        self.assertEqual(Pruefung.abstimmung[-1][0], 0)
        self.assertEqual(len(Kanal.offen), 2)

    def test_headset_antwortet_nicht(self):
        self.verbinden()
        self.gespraech()
        self.laufen(1.2)                        # zweimal Aushandeln ohne Antwort
        self.assertFalse(self.am_headset())
        self.assertEqual(Sprache.alle, [])
        self.assertIsNone(self.g.anfrage)

    def test_umstecken_mit_geschlossenen_kanaelen(self):
        self.verbinden()
        self.gespraech()
        Pruefung.verlauf.clear()
        self.zustimmen(2)
        v = Pruefung.verlauf
        self.assertLess(v.index("zu 4"), v.index("BT_RX Mixer EP5=1"))
        self.assertLess(v.index("BT Mode=ESCO"), v.index("BT_RX Mixer EP5=1"))
        self.assertLess(v.index("BT_RX Mixer EP5=1"), v.index("auf 4"))

    def lautsprecher(self, an):
        self.k.call(gs.NAME, gs.PFAD, gs.NAME, "Lautsprecher", GLib.Variant("(b)", (an,)), None, 0, -1, None, None)
        self.laufen()

    def test_lautsprecher_und_zurueck(self):
        self.verbinden()
        self.gespraech()
        self.zustimmen(2)
        self.lautsprecher(True)
        self.assertFalse(self.am_headset())
        self.assertFalse(Sprache.alle[-1].offen)
        self.assertEqual(self.mixer["BT Mode"], "Unconfigured")
        self.assertEqual(Pruefung.abstimmung[-1][0], 32)
        self.assertIn(("Geaendert", True, True, False), self.anzeige)
        self.lautsprecher(False)
        self.zustimmen(2)
        self.assertTrue(self.am_headset())

    def test_am_headset_umgeschaltet(self):
        self.verbinden()
        self.gespraech()
        self.zustimmen(2)
        s = Sprache.alle[-1]
        s.offen = False
        s.weg()                                 # Taste „aufs Handy“ am Headset
        self.laufen()
        self.assertFalse(self.am_headset())
        self.assertEqual(len(Kanal.offen), 2)
        self.assertEqual(self.hoeren(), [])     # holt sich den Ton nicht gleich wieder
        self.assertEqual(self.sagen("AT+BCC")[0], "OK")
        self.laufen()
        self.assertEqual(self.sagen("AT+BCS=2"), ["OK"])
        self.laufen()
        self.assertTrue(self.am_headset())

    def test_headset_faellt_aus_und_kommt_wieder(self):
        self.verbinden()
        self.gespraech()
        self.zustimmen(2)
        self.hf.close()
        self.laufen()
        self.assertFalse(self.am_headset())
        self.assertFalse(self.g.headset)
        self.assertEqual(len(Kanal.offen), 2)
        self.verbinden()                        # mitten im Gespräch
        self.assertEqual(self.start[0][:10], "+CIND: 1,0")
        self.sagen("AT+BCS=2")
        self.laufen()
        self.assertTrue(self.am_headset())

    def test_auflegen_waehrend_des_aushandelns(self):
        self.verbinden()
        p = self.gespraech()
        self.stand(p, 7)
        self.sagen("AT+BCS=2")
        self.laufen()
        self.assertEqual([s for s in Sprache.alle if s.offen], [])
        self.assertFalse(self.am_headset())
        self.assertEqual(Kanal.offen, [])

    def test_lautstaerke(self):
        self.verbinden()
        self.sagen("AT+VGS=9")
        self.gespraech()
        self.zustimmen(2)
        self.g.taste(1)
        self.assertEqual(self.hoeren(), ["+VGS: 10"])
        self.assertIn(("Lautstaerke", 10, 15), self.anzeige)
        self.sagen("AT+VGS=3")
        self.assertIn(("Lautstaerke", 3, 15), self.anzeige)
        self.assertEqual([x for x in Pruefung.abstimmung if isinstance(x, int)], [])      # Sprachmodul bleibt voll

    def test_geraeuschunterdrueckung_im_headset(self):
        self.verbinden()
        self.sagen("AT+NREC=0")
        self.gespraech()
        self.zustimmen(2)
        self.assertEqual(Pruefung.abstimmung[-1][0], 67)

    def test_ohne_headset_wie_bisher(self):
        p = self.gespraech()
        self.assertEqual(Pruefung.abstimmung, [(0, 16000, 4)])
        self.assertNotIn("BT_RX Mixer EP5", self.mixer)
        self.lautsprecher(True)
        self.assertEqual(Pruefung.abstimmung[-1], (32, 16000, 4))
        self.assertEqual(Pruefung.verlauf.count("auf 4"), 1)    # Kanäle bleiben offen
        self.stand(p, 7)
        self.assertEqual(Kanal.offen, [])


if __name__ == "__main__":
    unittest.main()
