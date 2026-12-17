#!/usr/bin/python3
# Tests für oriole-wlan-heilung; der Ablauf läuft gegen einen nachgebauten NetworkManager auf einem eigenen D-Bus
import importlib.machinery
import importlib.util
import os
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from gi.repository import Gio, GLib

lader = importlib.machinery.SourceFileLoader('heilung', os.path.join(os.path.dirname(__file__), 'oriole-wlan-heilung'))
h = importlib.util.module_from_spec(importlib.util.spec_from_loader('heilung', lader))
lader.exec_module(h)
A = h.attribut
U32 = lambda n: struct.pack('=I', n)


def vendor(oui, nummer, befehl=h.NL80211_CMD_VENDOR):
	return struct.pack('=BBH', befehl, 1, 0) + A(3, U32(5)) + A(195, U32(oui)) + A(196, U32(nummer)) + A(197, b'x' * 5)


class Netlink(unittest.TestCase):
	def test_nur_hang(self):
		self.assertTrue(h.ist_hang(vendor(0x001018, 33)))
		self.assertFalse(h.ist_hang(vendor(0x001A11, 33)))	# Google-Ereignis mit gleicher Nummer
		self.assertFalse(h.ist_hang(vendor(0x001018, 34)))
		self.assertFalse(h.ist_hang(vendor(0x001018, 33, befehl=46)))

	def test_muell(self):
		for n in range(40):
			h.ist_hang(vendor(0x001018, 33)[:n])
			list(h.nachrichten(b'\xff' * n))
		self.assertFalse(h.ist_hang(b''))

	def test_mehrere_nachrichten(self):
		eine = lambda typ, d: struct.pack('=IHHII', 16 + len(d), typ, 0, 0, 0) + d + b'\0' * (-len(d) % 4)
		daten = eine(43, b'abcde') + eine(44, vendor(0x001018, 33))
		self.assertEqual([t for t, _ in h.nachrichten(daten)], [43, 44])
		self.assertTrue(h.ist_hang(list(h.nachrichten(daten))[1][1]))


class Waechter(unittest.TestCase):
	def setUp(self):
		self.w = h.Waechter()

	def fehlversuche(self, n, netz='a', sichtbar=('a',), je=lambda n: True, jetzt=0):
		return [self.w.gescheitert(netz, sichtbar, je, jetzt) for _ in range(n)]

	def test_siebter_versuch_loest_einmal_aus(self):
		self.assertEqual(self.fehlversuche(9), [False] * 6 + [True] + [False] * 2)

	def test_erfolg_setzt_zurueck(self):
		self.fehlversuche(6)
		self.w.verbunden()
		self.assertEqual(self.fehlversuche(7), [False] * 6 + [True])
		self.w.verbunden()
		self.assertTrue(self.fehlversuche(7)[-1])

	def test_jedes_netz_in_reichweite_muss_scheitern(self):
		self.assertNotIn(True, self.fehlversuche(20, sichtbar=('a', 'b')))
		self.assertEqual(self.fehlversuche(7, netz='b', sichtbar=('a', 'b')), [False] * 6 + [True])

	def test_nie_verbundenes_netz(self):
		self.assertNotIn(True, self.fehlversuche(20, je=lambda n: False))

	def test_leere_liste(self):	# verklemmter Treiber findet auch keine Netze mehr
		self.assertTrue(self.fehlversuche(7, sichtbar=())[-1])

	def test_neues_netz_hebt_sperre_erst_nach_zwei_stunden_auf(self):
		self.fehlversuche(7)
		self.w.netze({'a', 'b'}, 3600)
		self.assertIsNotNone(self.w.gesperrt_seit)
		self.w.netze({'a', 'b'}, 7300)		# nicht neu
		self.assertIsNotNone(self.w.gesperrt_seit)
		self.w.netze({'a', 'b', 'c'}, 7300)
		self.assertIsNone(self.w.gesperrt_seit)

	def test_startversuche(self):
		s = h.Startversuche()
		self.assertEqual([s.noch_einer(t) for t in (0, 10, 20, 3605, 3606)], [True, True, False, True, False])


XML = '''<node>
<interface name="org.freedesktop.NetworkManager">
 <method name="GetDeviceByIpIface"><arg type="s" direction="in"/><arg type="o" direction="out"/></method>
 <property name="WirelessEnabled" type="b" access="read"/></interface>
<interface name="org.freedesktop.NetworkManager.Device">
 <property name="Managed" type="b" access="readwrite"/>
 <property name="ActiveConnection" type="o" access="read"/>
 <property name="AvailableConnections" type="ao" access="read"/>
 <signal name="StateChanged"><arg type="u"/><arg type="u"/><arg type="u"/></signal></interface>
<interface name="org.freedesktop.NetworkManager.Connection.Active"><property name="Connection" type="o" access="read"/></interface>
<interface name="org.freedesktop.NetworkManager.Settings.Connection">
 <method name="GetSettings"><arg type="a{sa{sv}}" direction="out"/></method></interface>
</node>'''
GERAET, VERSUCH, PROFIL = '/org/freedesktop/NetworkManager/Devices/4', '/a/1', '/s/1'


class FalscherNM:
	"""NetworkManager und Schnittstelle in einem eigenen Faden mit eigener Hauptschleife"""
	def __init__(self, adresse):
		self.funk, self.oben, self.startet = True, True, True
		self.verlauf = []
		self.bereit = threading.Event()
		self.adresse = adresse
		threading.Thread(target=self.lauf, daemon=True).start()
		self.bereit.wait(5)

	def lauf(self):
		kontext = GLib.MainContext()
		kontext.push_thread_default()
		self.bus = Gio.DBusConnection.new_for_address_sync(
			self.adresse, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
			None, None)
		arten = {i.name: i for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces}
		for pfad, art in ((h.NM_PFAD, h.NM), (GERAET, h.NM + '.Device'), (VERSUCH, h.NM + '.Connection.Active'),
				  (PROFIL, h.NM + '.Settings.Connection')):
			self.bus.register_object(pfad, arten[art], self.methode, self.lesen, self.schreiben)
		self.bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'RequestName',
				   GLib.Variant('(su)', (h.NM, 0)), None, 0, -1, None)
		self.bereit.set()
		GLib.MainLoop(kontext).run()

	def methode(self, bus, wer, pfad, art, name, args, ruf):
		if name == 'GetDeviceByIpIface':
			ruf.return_value(GLib.Variant('(o)', (GERAET,)))
		else:
			ruf.return_value(GLib.Variant('(a{sa{sv}})', ({'connection': {'timestamp': GLib.Variant('t', 5)}},)))

	def lesen(self, bus, wer, pfad, art, name):
		return {'WirelessEnabled': GLib.Variant('b', self.funk), 'Managed': GLib.Variant('b', True),
			'ActiveConnection': GLib.Variant('o', VERSUCH), 'Connection': GLib.Variant('o', PROFIL),
			'AvailableConnections': GLib.Variant('ao', [PROFIL])}[name]

	def schreiben(self, bus, wer, pfad, art, name, wert):
		self.verlauf.append((wert.unpack(), time.monotonic()))
		if wert.unpack():
			self.oben = self.startet
		# beim Abgeben bleibt eine laufende Schnittstelle oben (der echte setzt die MAC zurück und fährt sie wieder hoch)
		return True

	def zustand(self, neu, alt, grund):
		self.bus.emit_signal(None, GERAET, h.NM + '.Device', 'StateChanged', GLib.Variant('(uuu)', (neu, alt, grund)))


class FalschesNetlink:
	def __init__(self):
		self.lesen, self.schreiben = os.pipe()
		self.s = self
		self.fileno = lambda: self.lesen

	def melden(self):
		os.write(self.schreiben, b'h')

	def hang_gelesen(self):
		return os.read(self.lesen, 99) != b''


class Ablauf(unittest.TestCase):
	def setUp(self):
		self.daemon = subprocess.Popen(['dbus-daemon', '--session', '--nofork', '--print-address=1'],
					       stdout=subprocess.PIPE, text=True)
		self.addCleanup(self.daemon.stdout.close)
		self.addCleanup(self.daemon.wait)
		self.addCleanup(self.daemon.kill)
		adresse = self.daemon.stdout.readline().strip()
		self.nm = FalscherNM(adresse)
		ordner = tempfile.TemporaryDirectory()
		self.addCleanup(ordner.cleanup)
		h.MARKE = ordner.name + '/marke'
		h.WARTEN, h.FRIST_AN = 0.3, 0.6
		h.oben = lambda: self.nm.oben
		self.meldungen, self.ssr, self.runter = [], [], []
		h.melde = self.meldungen.append
		h.chip_aus_vormerken = lambda: self.ssr.append(1)

		def herunterfahren():
			self.runter.append(len(self.werte()))
			self.nm.oben = False
		h.herunterfahren = herunterfahren
		self.bus = Gio.DBusConnection.new_for_address_sync(
			adresse, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
			None, None)
		self.bus.set_exit_on_close(False)
		self.nm.bus.set_exit_on_close(False)
		self.nl = FalschesNetlink()
		self.dienst = h.Dienst(Gio, GLib, self.bus, self.nl)
		self.drehen(0.1)

	def drehen(self, sekunden):
		schleife = GLib.MainLoop()
		GLib.timeout_add(int(sekunden * 1000), schleife.quit)
		schleife.run()

	def werte(self):
		return [w for w, _ in self.nm.verlauf]

	def test_hang_startet_neu(self):
		self.nl.melden()
		self.drehen(1.2)
		self.assertEqual(self.werte(), [False, True])
		self.assertEqual(self.runter, [0])
		self.assertGreaterEqual(self.nm.verlauf[1][1] - self.nm.verlauf[0][1], 0.3)
		self.assertIn('WLAN läuft wieder', self.meldungen)
		self.assertFalse(os.path.exists(h.MARKE))
		self.assertIsNone(self.dienst.ablauf)
		self.nl.melden()	# noch einmal: bei HANG wie Android ohne Obergrenze
		self.drehen(1.3)
		self.assertEqual(self.werte(), [False, True] * 2)

	def test_hang_beim_hochfahren(self):
		def stuerzt_einmal_ab():
			if self.werte()[-1] and len(self.werte()) == 2:
				self.nl.melden()
			return self.nm.oben
		h.oben = stuerzt_einmal_ab
		self.nl.melden()
		self.drehen(3)
		self.assertEqual(self.werte(), [False, True] * 2)

	def test_wlan_abgeschaltet(self):
		self.nm.funk = False
		self.nl.melden()
		self.drehen(0.5)
		self.assertEqual(self.werte(), [])

	def test_start_misslingt(self):
		self.nm.startet = False
		self.nl.melden()
		self.drehen(5.5)
		self.assertEqual(self.werte(), [False, True] * 3)
		self.assertEqual(len(self.ssr), 2)
		self.assertIn('aufgegeben', self.meldungen[-1])
		self.assertIsNone(self.dienst.ablauf)

	def test_abschalten_waehrend_des_neustarts(self):
		self.nm.startet = False
		self.nl.melden()
		self.drehen(0.2)
		self.nm.funk = False
		self.drehen(1.5)
		self.assertEqual(self.werte(), [False, True])
		self.assertEqual(self.meldungen[-1], 'WLAN inzwischen abgeschaltet')

	def test_schnittstelle_bleibt_oben(self):
		h.oben = lambda: True
		self.nl.melden()
		self.drehen(1.5)
		self.assertEqual(self.runter, [0, 1])	# vor dem Abgeben und noch einmal danach
		self.assertEqual(self.werte(), [False, True])

	def test_fehler_beim_herunterfahren_gibt_wlan_zurueck(self):
		def scheitert():
			raise OSError('Probe')
		h.oben, h.herunterfahren = lambda: True, scheitert
		self.nl.melden()
		self.drehen(1.5)
		self.assertEqual(self.werte(), [False, True])

	def test_unterbrochener_neustart(self):
		open(h.MARKE, 'w').close()
		h.Dienst(Gio, GLib, self.bus, FalschesNetlink())
		self.drehen(1.3)
		self.assertEqual(self.werte(), [False, True])
		self.assertFalse(os.path.exists(h.MARKE))

	def versuche(self, n, alt, grund):
		for _ in range(n):
			self.nm.zustand(h.VORBEREITUNG, 30, 0)
			self.nm.zustand(h.GESCHEITERT, alt, grund)
		self.drehen(1.4)

	def test_sieben_gescheiterte_verbindungen(self):
		self.versuche(6, 50, 11)
		self.assertEqual(self.werte(), [])
		self.versuche(1, 70, 5)
		self.assertEqual(self.werte(), [False, True])
		self.assertEqual(len(self.ssr), 1)
		self.versuche(9, 50, 11)	# gesperrt bis zur nächsten gelungenen Verbindung
		self.assertEqual(len(self.werte()), 2)
		self.nm.zustand(h.AKTIV, 90, 0)
		self.versuche(7, 50, 11)
		self.assertEqual(len(self.werte()), 4)

	def test_zaehlt_nicht(self):
		self.versuche(8, 60, 7)		# falsches Passwort
		self.versuche(8, 50, 53)	# Netz nicht da
		self.versuche(8, 100, 8)	# bestehende Verbindung verloren
		self.assertEqual(self.werte(), [])


if __name__ == '__main__':
	unittest.main()
