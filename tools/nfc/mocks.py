"""logind, screen lock, notifications, NetworkManager"""
import sys
from gi.repository import Gio, GLib
X = """<node><interface name="org.freedesktop.login1.Manager"><method name="GetUser"><arg type="u" direction="in"/><arg type="o" direction="out"/></method></interface>
<interface name="org.freedesktop.login1.User"><property name="Display" type="(so)" access="read"/></interface>
<interface name="org.freedesktop.login1.Session"><property name="LockedHint" type="b" access="read"/></interface>
<interface name="org.freedesktop.Notifications"><method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="as" direction="in"/><arg type="a{sv}" direction="in"/><arg type="i" direction="in"/><arg type="u" direction="out"/></method></interface>
<interface name="org.freedesktop.NetworkManager"><method name="AddAndActivateConnection"><arg type="a{sa{sv}}" direction="in"/><arg type="o" direction="in"/><arg type="o" direction="in"/><arg type="o" direction="out"/><arg type="o" direction="out"/></method></interface>
<interface name="test.Lock"><method name="Set"><arg type="b" direction="in"/></method><method name="Tap"><arg type="u" direction="in"/></method></interface></node>"""
I = {i.name: i for i in Gio.DBusNodeInfo.new_for_xml(X).interfaces}
v, s = Gio.bus_get_sync(Gio.BusType.SYSTEM), Gio.bus_get_sync(Gio.BusType.SESSION)
locked = [False]
def h(c, w, p, i, m, a, r):
    if m == "Notify": print("NOTE", a.unpack()[1:6], flush=True); r.return_value(GLib.Variant("(u)", (5,)))
    elif m == "GetUser": r.return_value(GLib.Variant("(o)", ("/user",)))
    elif m == "AddAndActivateConnection": print("WIFI", a.unpack()[0], flush=True); r.return_value(GLib.Variant("(oo)", ("/", "/")))
    elif m == "Set":
        locked[0] = a.unpack()[0]
        v.emit_signal(None, "/session", "org.freedesktop.DBus.Properties", "PropertiesChanged", GLib.Variant("(sa{sv}as)", ("org.freedesktop.login1.Session", {"LockedHint": GLib.Variant("b", locked[0])}, [])))
        r.return_value(None)
    elif m == "Tap": s.emit_signal(None, "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "ActionInvoked", GLib.Variant("(us)", (a.unpack()[0], "go"))); r.return_value(None)
g = lambda c, w, p, i, n: GLib.Variant("(so)", ("1", "/session")) if n == "Display" else GLib.Variant("b", locked[0])
for bus, path, n in ((v, "/org/freedesktop/login1", "org.freedesktop.login1.Manager"), (v, "/user", "org.freedesktop.login1.User"), (v, "/session", "org.freedesktop.login1.Session"),
                     (v, "/org/freedesktop/NetworkManager", "org.freedesktop.NetworkManager"), (s, "/org/freedesktop/Notifications", "org.freedesktop.Notifications"), (s, "/t", "test.Lock")):
    bus.register_object(path, I[n], h, g, None)
for bus, n in ((v, "org.freedesktop.login1"), (v, "org.freedesktop.NetworkManager"), (s, "org.freedesktop.Notifications"), (s, "test.Lock")):
    Gio.bus_own_name_on_connection(bus, n, 0, None, None)
GLib.MainLoop().run()
