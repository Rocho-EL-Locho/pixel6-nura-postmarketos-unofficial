#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""bt-gespraech-probe.py: Umschalten zwischen Headset, Lautsprecher und Hörer ohne Anruf prüfen (als root auf dem Handy, Headset
verbunden). Täuscht oriole-gespraech ein Gespräch vor; vom Modem kommt dabei kein Ton."""
import subprocess
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, "/usr/lib/oriole/modem")
import gespraech as g  # noqa: E402
from gi.repository import Gio, GLib, GLibUnix  # noqa: E402

g.Gio, g.GLib, g.GLibUnix = Gio, GLib, GLibUnix
g.STUFEN_DATEI = "/run/bt-gespraech-probe.json"
NAMEN = ("BT Mode", "BT_RX Sample Rate", "BT_RX Mixer EP5", "EP4 TX Mixer BT_TX", "TDM_0_RX Mixer EP5", "EP4 TX Mixer INTERNAL_MIC_TX",
         "Voice Call Mic Source", "Audio DSP Mode")


def laufen(s):
    ende = time.monotonic() + s
    while time.monotonic() < ende:
        GLib.MainContext.default().iteration(False) or time.sleep(0.002)


def zeigen(was):
    print("%-34s Ausgang %-12s %s, Kanäle %d" % (was, d.g.weg, " ".join(str(g.mixer(n)) for n in NAMEN), len(d.g.kanaele)), flush=True)


def lautsprecher(an):
    v.call(g.NAME, g.PFAD, g.NAME, "Lautsprecher", GLib.Variant("(b)", (an,)), None, 0, -1, None, None)
    laufen(4)


subprocess.run(["systemctl", "stop", "oriole-gespraech"], check=True)
v = Gio.bus_get_sync(Gio.BusType.SYSTEM)
try:
    Gio.bus_own_name_on_connection(v, g.NAME, 0, None, None)
    v.signal_subscribe(None, g.NAME, "Lautstaerke", g.PFAD, None, 0, lambda c, s, p, i, n, a: print("  Lautstärke", a.unpack()))
    d = g.Dienst(v)
    laufen(1)
    print("Mixer:", ", ".join(NAMEN))
    zeigen("vorher")
    d.stand("/probe", 4)
    zeigen("Gespräch beginnt")
    laufen(4)
    zeigen("4 s später")
    d.taste(-1), laufen(0.5)
    lautsprecher(True)
    zeigen("Lautsprecher an")
    lautsprecher(False)
    zeigen("Lautsprecher aus")
    d.weg()
    laufen(1)
    zeigen("aufgelegt")
finally:
    v.close_sync(None)
    subprocess.run(["systemctl", "start", "oriole-gespraech"], check=True)
