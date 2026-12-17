#!/bin/sh
# Prüft die KWin-Erweiterung oriole-rand in einem eigenen, unsichtbaren KWin (auf dem Handy oder am Rechner), ohne die
# laufende Sitzung zu berühren. Aufruf: rand-test.sh [PLUGIN_PFAD] – PLUGIN_PFAD enthält kwin/plugins/oriole-rand.so
# (ohne Angabe die installierte Fassung). Ausgabe: was die App und was der Dienst je Fingerbewegung bekommt.
if [ -z "$RAND_INNEN" ]; then
	T=$(mktemp -d) && cp "$0" "$T/test.sh" && mkdir -m700 "$T/lauf" "$T/heim"
	env -i RAND_INNEN="$T" PATH="$PATH" LANG=C.UTF-8 HOME="$T/heim" XDG_RUNTIME_DIR="$T/lauf" QT_PLUGIN_PATH="$1" \
		timeout 60 dbus-run-session -- sh "$T/test.sh" 2>/dev/null | grep -E '^(==|  App|  Dienst|KWin|geladen)'
	rm -rf "$T"
	exit
fi
cd "$RAND_INNEN" || exit 1
export KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 GTK_A11Y=none GSK_RENDERER=cairo WAYLAND_DISPLAY=wayland-rand GDK_BACKEND=wayland
cat > finger.py <<'PY'
# spricht org_kde_kwin_fake_input direkt über den Wayland-Anschluss
import os, socket, struct, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(os.path.join(os.environ['XDG_RUNTIME_DIR'], os.environ['WAYLAND_DISPLAY']))
def ruf(obj, op, daten=b''): s.sendall(struct.pack('=IHH', obj, op, 8 + len(daten)) + daten)
def text(t):
	b = t.encode() + b'\0'
	return struct.pack('=I', len(b)) + b + b'\0' * (-len(b) % 4)
fix = lambda v: int(v * 256)
ruf(1, 1, struct.pack('=I', 2)); ruf(1, 0, struct.pack('=I', 3))	# get_registry, sync
puffer, name = b'', None
while name is None or puffer:
	puffer += s.recv(65536)
	while len(puffer) >= 8:
		obj, op, n = struct.unpack('=IHH', puffer[:8])
		if len(puffer) < n: break
		if obj == 2 and op == 0:
			nr, l = struct.unpack('=II', puffer[8:16])
			if puffer[16:16 + l - 1] == b'org_kde_kwin_fake_input': name = nr
		puffer = puffer[n:]
ruf(2, 0, struct.pack('=I', name) + text('org_kde_kwin_fake_input') + struct.pack('=II', 4, 4))
ruf(4, 0, text('rand-test') + text('test')); time.sleep(.4)	# Touchgerät entsteht erst jetzt
for wort in sys.argv[1:]:
	w = wort.split(',')
	if w[0] == 's': time.sleep(int(w[1]) / 1000); continue
	if w[0] == 'u': ruf(4, 6, struct.pack('=I', int(w[1])))
	else: ruf(4, 4 if w[0] == 'd' else 5, struct.pack('=Iii', int(w[1]), fix(float(w[2])), fix(float(w[3]))))
	ruf(4, 8)
time.sleep(.2)
PY
cat > fenster.py <<'PY'
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk
def start(app):
	w = Gtk.ApplicationWindow(application=app, decorated=False)
	k = Gtk.Button(label='x'); k.connect('clicked', lambda *_: print('KLICK', flush=True)); w.set_child(k)
	w.fullscreen(); w.present()
a = Gtk.Application(application_id='org.test.Fenster'); a.connect('activate', start); a.run(None)
PY
cat > filter.py <<'PY'
import re, sys
for z in sys.stdin:
	m = re.search(r'wl_touch\S*\d\.((down|motion|up|cancel)\(.*)', z)
	if m or z.startswith('KLICK'): print('  App:', m[1] if m else 'KLICK')
PY
cat > dienst.py <<'PY'
from gi.repository import Gio, GLib
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
bus.signal_subscribe('org.kde.KWin', 'org.oriole.Rand', None, '/org/oriole/Rand', None, Gio.DBusSignalFlags.NONE, lambda b, s, p, i, n, w: print(
	'  Dienst:', n, *(round(v) if isinstance(v, float) else v for v in w.unpack()), flush=True))
Gio.bus_own_name_on_connection(bus, 'org.oriole.Zurueck', Gio.BusNameOwnerFlags.NONE, None, None)
GLib.MainLoop().run()
PY
kwin_wayland --virtual --width 1080 --height 2400 --no-lockscreen --no-global-shortcuts --socket wayland-rand >kwin.log 2>&1 &
KWIN=$!
sleep 4
busctl --user get-property org.kde.KWin /Plugins org.kde.KWin.Plugins LoadedPlugins | grep -q '"oriole-rand"' && echo "geladen: ja" || echo "geladen: NEIN"
WAYLAND_DEBUG=1 python3 fenster.py 2>&1 | python3 -u filter.py &
sleep 4
t() { echo "== $1"; shift; python3 finger.py "$@"; sleep .3; }
wisch() { for i in 1 2 3 4; do printf 's,15 m,0,%s,%s ' $(($1 + $3 * i)) $(($2 + $4 * i)); done; }
# Skalierung 1: 1 logischer Pixel = 1 Panel-Pixel, Randzone 79 px
t "ohne Dienst: Wisch gehört der App" d,0,5,1000 $(wisch 5 1000 40 2) u,0
python3 dienst.py & sleep 2
t "Tippen ganz links (Klick)" d,0,3,1000 s,60 u,0
t "Tippen ganz rechts (Klick)" d,0,1077,1000 s,60 u,0
t "Wisch von links (App: cancel, Dienst: Verlauf)" d,0,5,1000 $(wisch 5 1000 40 2) u,0
t "Wisch von rechts (ebenso)" d,0,1075,1000 $(wisch 1075 1000 -40 2) u,0
t "am Rand blättern (App)" d,0,20,1000 $(wisch 20 1000 2 40) u,0
t "lang drücken, dann ziehen (App)" d,0,5,1000 s,300 m,0,200,1000 u,0
t "zweiter Finger vorher (App)" d,0,5,1000 d,1,500,1200 m,0,200,1000 u,0 u,1
t "zweiter Finger danach (nur Dienst)" d,0,5,1000 m,0,100,1000 d,1,500,1200 m,1,520,1200 m,0,200,1000 u,0 u,1
t "unterste 48 dp (App)" d,0,5,2350 $(wisch 5 2350 40 2) u,0
t "danach tippen in der Mitte (Klick)" d,0,500,1000 s,60 u,0
kill -0 $KWIN && echo "KWin läuft noch" || echo "KWin ABGESTÜRZT"
kill $KWIN $(jobs -p) 2>/dev/null; sleep 1; kill -9 $KWIN 2>/dev/null
