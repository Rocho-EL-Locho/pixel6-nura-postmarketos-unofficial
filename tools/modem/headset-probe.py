#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""headset-probe.py [Sekunden]: Ton zum Bluetooth-Headset ohne Anruf prüfen (als root auf dem Handy, Headset verbunden).

Holt die Sprachverbindung über oriole-headset und benutzt Androids Weg für Internettelefonie (PCM 16 und 17, mixer_paths.xml:
voip-playbackP bt, voip-recordC bt-mic): erst ein Ton ins Headset, dann eine Aufnahme von dessen Mikrofon und deren Wiedergabe.
Bleibt beides stumm, fließt zwischen AoC und Bluetooth-Chip nichts; dann liegt es nicht an der Telefonie."""
import array
import math
import os
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, "/usr/lib/oriole/modem")
import gespraech as g  # noqa: E402
from gi.repository import Gio, GLib  # noqa: E402

DAUER = int(sys.argv[1]) if len(sys.argv) > 1 else 4
FORMAT = ["-q", "-t", "raw", "-f", "S16_LE", "-c", "1", "-r", "48000"]       # ein Kanal: Stereo liefe mit halber Geschwindigkeit
v = Gio.bus_get_sync(Gio.BusType.SYSTEM)


def headset(methode, args=None):
    return v.call_sync(g.HEADSET, g.HPFAD, g.HEADSET, methode, args, None, 0, 20000, None).unpack()


def pegel(roh):
    w = array.array("h", roh[:len(roh) // 2 * 2])
    return 20 * math.log10(max(math.sqrt(sum(x * x for x in w) / max(len(w), 1)), 1) / 32768)


da, name = headset("Stand")
if not da:
    sys.exit("kein Headset verbunden")
rate, nrec = headset("Ton", GLib.Variant("(b)", (True,)))
print("Sprachverbindung steht: %d Hz, Geräuschunterdrückung am %s" % (rate, "Telefon" if nrec else "Headset"))
sr, art = g.FUNKART[rate]
vorher = {}
try:
    time.sleep(g.NACH_AUFBAU / 1000)
    for n, w in {"BT_RX Sample Rate": sr, "BT_TX Sample Rate": sr, "BT_RX Format": "S16_LE", "BT_TX Format": "S16_LE", "BT_RX Chan": "One",
                 "BT_TX Chan": "One", "BT Mode": art, "Audio Capture Mic Source": "BT_MIC", "BT_RX Mixer VOIP": "1",
                 "VOIP TX Mixer BT_TX": "1"}.items():
        vorher[n] = g.mixer(n, w)
    with tempfile.TemporaryDirectory() as o:
        ton = array.array("h", (int(8000 * math.sin(2 * math.pi * 600 * i / 48000)) for i in range(48000 * DAUER)))
        with open(o + "/ton", "wb") as f:
            ton.tofile(f)
        print("Ton 600 Hz ins Headset …", flush=True)
        subprocess.run(["aplay", "-D", "hw:0,16", *FORMAT, o + "/ton"])
        print("jetzt %d s ins Headset sprechen …" % DAUER, flush=True)
        subprocess.run(["arecord", "-D", "hw:0,17", *FORMAT, "-d", str(DAUER), o + "/auf"])
        if os.path.exists(o + "/auf"):
            with open(o + "/auf", "rb") as f:
                print("Mikrofon des Headsets: %.0f dBFS (stumm: unter -85)" % pegel(f.read()))
            print("Wiedergabe der Aufnahme …", flush=True)
            subprocess.run(["aplay", "-D", "hw:0,16", *FORMAT, o + "/auf"])
finally:
    for n, w in reversed(list(vorher.items())):
        if w is not None:
            g.mixer(n, w)
    headset("Ton", GLib.Variant("(b)", (False,)))
