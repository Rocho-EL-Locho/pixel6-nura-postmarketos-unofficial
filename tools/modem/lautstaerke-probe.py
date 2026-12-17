#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""lautstaerke-probe.py: Sprachmodul und Lautstärketasten ohne Anruf prüfen (als root auf dem Handy). Täuscht oriole-gespraech ein Gespräch
vor, drückt simulierte Tasten, wechselt Ausgang und Bandbreite. Vom Modem kommt dabei kein Ton."""
import subprocess
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, "/usr/lib/oriole/modem")
import gespraech as g  # noqa: E402
from evdev import UInput, ecodes  # noqa: E402
from gi.repository import Gio, GLib, GLibUnix  # noqa: E402

g.Gio, g.GLib, g.GLibUnix = Gio, GLib, GLibUnix
g.STUFEN_DATEI = "/run/lautstaerke-probe.json"
TASTEN = [g.LEISER, g.LAUTER, g.EINSCHALTTASTE]


def laufen(s):
    ende = time.monotonic() + s
    while time.monotonic() < ende:
        GLib.MainContext.default().iteration(False) or time.sleep(0.002)


def druecken(code, s=0.05):
    u.write(1, code, 1), u.syn(), laufen(s), u.write(1, code, 0), u.syn(), laufen(0.1)


subprocess.run(["systemctl", "stop", "oriole-gespraech"], check=True)
try:
    u = UInput({ecodes.EV_KEY: TASTEN}, name="probe-tasten")
    time.sleep(0.5)
    v = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    Gio.bus_own_name_on_connection(v, g.NAME, 0, None, None)
    stumm = []
    d = g.Dienst(v)
    d.klingeln_stumm = lambda *_: stumm.append(time.monotonic())
    laufen(0.5)
    d.stand("/probe", 3)
    laufen(0.3)
    for code, name in ((g.LEISER, "leiser"), (g.EINSCHALTTASTE, "Einschalttaste")):
        n = len(stumm)
        druecken(code)
        print("es klingelt,", name, "→ stumm geschaltet:", len(stumm) == n + 1, "| DSP-Modus", g.mixer("Audio DSP Mode"))
    print("Musiklautstärke vorher:", g.mixer("PCM Playback Volume"), "DSP-Modus", g.mixer("Audio DSP Mode"))
    d.stand("/probe", 4)
    laufen(0.5)
    print("abgefangen:", [x.name for x, _ in d.tasten.geraete], "| DSP-Modus", g.mixer("Audio DSP Mode"), "| stumm", g.mixer("Incall Sink Mute"))
    for code, name in ((g.LAUTER, "lauter"), (g.LAUTER, "lauter"), (g.LAUTER, "lauter (schon höchste)"), (g.LEISER, "leiser")):
        druecken(code)
        print(name, "→ Stufe", d.g.stufen[d.g.weg] + 1)
    druecken(g.LEISER, 1.5)
    print("leiser gehalten → Stufe", d.g.stufen[d.g.weg] + 1)
    d.laut = True
    d.g.umschalten("lautsprecher")
    druecken(g.LAUTER)
    print("Lautsprecher, lauter → Stufe", d.g.stufen["lautsprecher"] + 1)
    d.format({"rate": 32000})
    laufen(1)
    d.weg()
    laufen(0.3)
    print("danach: Tasten frei", d.tasten is None, "| DSP-Modus", g.mixer("Audio DSP Mode"), "| gemerkt", open(g.STUFEN_DATEI).read())
    u.close()
finally:
    v.close_sync(None)
    subprocess.run(["systemctl", "start", "oriole-gespraech"], check=True)
