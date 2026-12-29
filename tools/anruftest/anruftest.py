#!/usr/bin/env python3
"""anruftest.py [Port]: Testseite für Internet- und Videoanrufe (#43), auf dem Handy als normaler Benutzer starten und im Browser öffnen.

Liefert index.html nur an dieses Gerät aus, misst nebenher Temperatur, Strom, Bildschirm, Tonwege und wer den Videocodec benutzt, und legt den
Bericht der Seite in ~/anruftest-<Zeit>.json ab. Aufnahmen verlassen den Browser nicht. Docs: docs/2026-12-29-internetanrufe.md
"""
import glob
import json
import os
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

H = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765


def lies(p):
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return None


def pactl(*a):
    try:
        return json.loads(subprocess.run(["pactl", "-f", "json", *a], capture_output=True, text=True, timeout=3).stdout or "null")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def codec():
    """Browserprozesse, die einen Encoder oder Decoder offen haben"""
    aus = set()
    namen = {os.path.basename(p): lies(p + "/name") or "" for p in glob.glob("/sys/class/video4linux/video*")}
    for fd in glob.glob("/proc/[0-9]*/fd/*"):
        try:
            z = os.path.basename(os.readlink(fd))
        except OSError:
            continue
        if z in namen and any(w in namen[z].lower() for w in ("mfc", "enc", "dec", "codec")):
            aus.add("%s: %s" % (lies(fd.split("/fd/")[0] + "/comm"), namen[z]))
    return sorted(aus)


def zustand():
    z = {"zeit": round(time.time(), 1), "temperatur": {}, "bildschirm": next((lies(p) for p in glob.glob("/sys/class/drm/card*-DSI-*/dpms")), None)}
    for p in glob.glob("/sys/class/thermal/thermal_zone*"):
        t = lies(p + "/temp")
        if t and t.lstrip("-").isdigit():
            z["temperatur"][lies(p + "/type")] = round(int(t) / 1000, 1)
    for p in glob.glob("/sys/class/power_supply/*"):
        if lies(p + "/type") == "Battery" and lies(p + "/current_now"):
            z["akku"] = {"mA": round(int(lies(p + "/current_now")) / 1000), "V": round(int(lies(p + "/voltage_now") or 0) / 1e6, 2), "%": lies(p + "/capacity"),
                         "status": lies(p + "/status")}
    z["codec"] = codec()
    s, q = pactl("list", "sink-inputs"), pactl("list", "source-outputs")
    sinks, quellen = {x["index"]: x for x in pactl("list", "sinks") or []}, {x["index"]: x for x in pactl("list", "sources") or []}
    z["ton"] = {"aus": [{"app": x["properties"].get("application.name"), "rolle": x["properties"].get("media.role"), "geraet": sinks.get(x["sink"], {}).get("name"),
                         "weg": sinks.get(x["sink"], {}).get("active_port")} for x in s or []],
                "ein": [{"app": x["properties"].get("application.name"), "geraet": quellen.get(x["source"], {}).get("name"),
                         "weg": quellen.get(x["source"], {}).get("active_port")} for x in q or []]}
    return z


class Seite(BaseHTTPRequestHandler):
    def antwort(self, code, art, daten):
        self.send_response(code)
        self.send_header("Content-Type", art)
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(daten)

    def gut(self):
        # nur dieses Gerät und nur unsere Seite: eine fremde Webseite darf den Zustand nicht abfragen
        return self.headers.get("Host") in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT) and self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin")

    def do_GET(self):
        if not self.gut():
            self.antwort(403, "text/plain", b"")
        elif self.path.split("?")[0] == "/":
            with open(H + "/index.html", "rb") as f:
                self.antwort(200, "text/html; charset=utf-8", f.read())
        elif self.path == "/zustand":
            self.antwort(200, "application/json", json.dumps(zustand()).encode())
        else:
            self.antwort(404, "text/plain", b"")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not self.gut() or self.path != "/bericht" or not 0 < n < 5_000_000:
            return self.antwort(403, "text/plain", b"")
        try:
            b = json.loads(self.rfile.read(n))
        except ValueError:
            return self.antwort(400, "text/plain", b"")
        p = os.path.expanduser("~/anruftest-%s.json" % time.strftime("%Y-%m-%d-%H%M%S"))
        with open(p, "w") as f:
            json.dump(b, f, indent=1, ensure_ascii=False)
        print("Bericht:", p, flush=True)
        self.antwort(200, "text/plain; charset=utf-8", p.encode())

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Im Browser öffnen: http://localhost:%d/" % PORT, flush=True)
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Seite).serve_forever()
    except KeyboardInterrupt:
        pass
