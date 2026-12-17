#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ohr-probe.py [Sekunden]: oriole-ohr ohne Anruf prüfen (als root). Gibt sich als oriole-gespraech aus und meldet ein Gespräch am
Hörer, ohne Ton und ohne Funk. Solange geht der Bildschirm aus, wenn man den Sensor oben am Display abdeckt. Danach läuft der
echte Dienst wieder. Nicht während eines Gesprächs benutzen."""
import subprocess
import sys

from gi.repository import Gio, GLib

NAME, PFAD = "org.oriole.Gespraech", "/org/oriole/Gespraech"
XML = """<node><interface name="org.oriole.Gespraech"><method name="Stand"><arg type="b" direction="out"/><arg type="b" direction="out"/>
<arg type="b" direction="out"/></method></interface></node>"""
ton = True
dauer = int(sys.argv[1]) if len(sys.argv) > 1 else 60
v = Gio.bus_get_sync(Gio.BusType.SYSTEM)
stand = v.call_sync(NAME, PFAD, NAME, "Stand", None, None, 0, 5000, None).unpack()
if stand[0]:
    sys.exit("Es läuft gerade ein Gespräch.")


def melden():
    v.emit_signal(None, PFAD, NAME, "Geaendert", GLib.Variant("(bbb)", (ton, False, False)))


def ende():
    global ton
    ton = False
    melden()
    GLib.timeout_add(300, schleife.quit)


subprocess.run(["systemctl", "stop", "oriole-gespraech"], check=True)
try:
    schleife = GLib.MainLoop()
    v.register_object(PFAD, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0],
                      lambda b, s, p, i, m, a, r: r.return_value(GLib.Variant("(bbb)", (ton, False, False))), None, None)
    Gio.bus_own_name_on_connection(v, NAME, 0, lambda *_: melden(), lambda *_: schleife.quit())
    GLib.timeout_add_seconds(dauer, ende)
    print("Vorgetäuschtes Gespräch, %d s" % dauer, flush=True)
    schleife.run()
finally:
    v.close_sync(None)
    subprocess.run(["systemctl", "start", "oriole-gespraech"], check=True)
