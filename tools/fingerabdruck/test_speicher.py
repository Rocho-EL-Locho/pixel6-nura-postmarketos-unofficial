#!/usr/bin/env python3
"""Prüft speicher.py ohne Handy: python3 tools/fingerabdruck/test_speicher.py"""
import importlib.util, os, struct, tempfile, unittest

s = importlib.util.spec_from_file_location("speicher", os.path.dirname(os.path.realpath(__file__)) + "/speicher.py")
sp = importlib.util.module_from_spec(s)
s.loader.exec_module(sp)
sp.log = lambda *a: None


class FalschesRpmb:
	def __init__(self, ablauf):
		self.ablauf = ablauf

	def sende(self, sicher, normal, lesen):
		self.ablauf.append(("rpmb", len(sicher), len(normal)))
		return bytes(lesen)


def rpmb(art, sicher):
	r = sp.Rpmb.rahmen(art)
	e = sp.Rpmb.rahmen(sp.R_ERGEBNIS)
	return struct.pack("<IIII", 512 if sicher else 0, 512, 512, 0) + (r + e if sicher else r)


class Test(unittest.TestCase):
	def setUp(self):
		self.t = tempfile.TemporaryDirectory()
		os.mkdir(self.t.name + "/persist")
		with open(self.t.name + "/persist/0", "wb") as f:
			f.write(b"alt" * 100)
		self.ablauf = []

	def dienst(self, echt):
		d = sp.Dienst(self.t.name, echt, FalschesRpmb(self.ablauf))
		self.assertEqual(d.bearbeite(sp.OPEN, 0, struct.pack("<I", 1) + b"persist/0"), (sp.OK, struct.pack("<I", 1)))
		return d

	def inhalt(self):
		with open(self.t.name + "/persist/0", "rb") as f:
			return f.read()

	def test_trocken_aendert_nichts(self):
		d, vorher = self.dienst(False), self.inhalt()
		self.assertEqual(d.bearbeite(sp.WRITE, 4, struct.pack("<QII", 0, 1, 0) + b"NEU"), (sp.OK, b""))
		self.assertEqual(d.bearbeite(sp.READ, 0, struct.pack("<IIQ", 1, 3, 0)), (sp.OK, b"NEU"))
		self.assertEqual(d.bearbeite(sp.RPMB, 2, rpmb(sp.R_WRITE, True))[0], sp.GENERIC)
		self.assertEqual(self.inhalt(), vorher)
		self.assertEqual(self.ablauf, [])

	def test_schluessel_nie(self):
		for echt in (False, True):
			d = self.dienst(echt)
			self.assertEqual(d.bearbeite(sp.RPMB, 0, rpmb(sp.R_KEY, True))[0], sp.GENERIC)
			self.assertEqual(d.bearbeite(sp.RPMB, 0, rpmb(sp.R_KEY, False))[0], sp.GENERIC)
		self.assertEqual(self.ablauf, [])

	def test_lesen_immer(self):
		self.assertEqual(self.dienst(False).bearbeite(sp.RPMB, 0, rpmb(sp.R_READ, False))[0], sp.OK)

	def test_dateien_vor_dem_rpmb_sichern(self):
		d = self.dienst(True)
		d.dateien["persist/0"].sichern = lambda: self.ablauf.append("gesichert")
		d.bearbeite(sp.WRITE, 0, struct.pack("<QII", 0, 1, 0) + b"NEU")
		self.assertEqual(d.bearbeite(sp.RPMB, 2, rpmb(sp.R_WRITE, True))[0], sp.OK)
		self.assertEqual(self.ablauf, ["gesichert", ("rpmb", 512, 512)])
		self.assertEqual(self.inhalt()[:3], b"NEU")

	def test_namen(self):
		d = self.dienst(True)
		for n in (b"/etc/passwd", b"../x", b"persist/../../x", b""):
			with self.assertRaises(PermissionError):
				d.bearbeite(sp.OPEN, 0, struct.pack("<I", 1) + n)

	def test_neue_datei(self):
		d = self.dienst(True)
		self.assertEqual(d.bearbeite(sp.OPEN, 0, struct.pack("<I", 1) + b"0")[0], sp.OK)
		self.assertTrue(os.path.exists(self.t.name + "/0"))
		self.assertEqual(d.bearbeite(0x1E, 0, b""), (sp.OK, b""))
		self.assertEqual(d.bearbeite(0x1A, 0, b"")[0], sp.UNIMPL)


unittest.main()
