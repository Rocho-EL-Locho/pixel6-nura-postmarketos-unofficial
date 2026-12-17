#!/usr/bin/env python3
"""Prüfungen für oriole-helligkeit-vorgabe (Androids Helligkeitskurve als Startwert für KWin). Braucht ambient_light.py
aus dem Repo oriole-sensors: ORIOLE_SENSORS=<Checkout>/src, Vorgabe ~/Projekte/oriole/oriole-sensors/src."""
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import unittest

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("ORIOLE_SENSORS", os.path.expanduser("~/Projekte/oriole/oriole-sensors/src")))
sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("vorgabe", H + "/oriole-helligkeit-vorgabe")
vorgabe = importlib.util.module_from_spec(importlib.util.spec_from_loader(lader.name, lader))
lader.exec_module(vorgabe)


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


if __name__ == "__main__":
    unittest.main()
