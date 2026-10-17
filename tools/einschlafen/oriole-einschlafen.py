#!/usr/bin/python3
# oriole-einschlafen – Pixel 6 (S.1c): schlafen, sobald das Display aus ist (wie Android)
#
# gsd-power schläft erst nach 15 min Leerlauf ein; nach jedem Hintergrund-Wecken
# (WLAN, Wecker) blieb das Handy dann wieder ≥ 15 min wach. Dieser Dienst schickt
# das Handy im Akkubetrieb schlafen, wenn das Display
#   - nach dem Aufwachen aus bleibt (Hintergrund-Wecken): nach SCHLAF_NACH_WECKEN s,
#   - vom Nutzer/Leerlauf ausgeschaltet wurde:            nach SCHLAF_NACH_AUS s,
# außer ein Programm hält eine logind-Sperre („sleep“, block; z. B. offene SSH-Sitzung,
# Medienwiedergabe über gnome-session). Am Kabel nie (wie gsd-power).
# Einstellungen in /etc/oriole-s2idle.conf (0 = aus), Notschalter:
#   systemctl mask --now oriole-einschlafen.service
import json
import os
import subprocess
import time

KONF = '/etc/oriole-s2idle.conf'
TAKT = 2
ANLAUF = 120		# s nach dem Start: nie (Phosh startet, Display-Zustand unklar)


def einstellungen():
	werte = {'SCHLAF_NACH_WECKEN': 20, 'SCHLAF_NACH_AUS': 60}
	try:
		with open(KONF) as f:
			for zeile in f:
				schluessel, _, wert = zeile.partition('=')
				schluessel = schluessel.strip()
				if schluessel in werte:
					try:
						werte[schluessel] = int(wert.split('#')[0].strip().strip('"'))
					except ValueError:
						pass
	except OSError:
		pass
	return werte


def display_aus():
	for karte in os.listdir('/sys/class/drm'):
		if karte.endswith('-DSI-1'):
			try:
				with open(f'/sys/class/drm/{karte}/dpms') as f:
					return f.read().strip() == 'Off'
			except OSError:
				return False
	return False


def bus(*argumente):
	r = subprocess.run(['busctl', '--json=short', *argumente], capture_output=True, text=True)
	return json.loads(r.stdout)['data'] if r.returncode == 0 else None


def am_kabel():
	# wie UPower „OnBattery“: irgendeine Netz-/USB-Quelle online (ohne Lesbares: am Kabel)
	gefunden = False
	for quelle in os.listdir('/sys/class/power_supply'):
		try:
			with open(f'/sys/class/power_supply/{quelle}/type') as f:
				if f.read().strip() not in ('USB', 'Mains'):
					continue
			with open(f'/sys/class/power_supply/{quelle}/online') as f:
				if f.read().strip() == '1':
					return True
			gefunden = True
		except OSError:
			pass
	return not gefunden


def sperren():
	daten = bus('call', 'org.freedesktop.login1', '/org/freedesktop/login1',
		    'org.freedesktop.login1.Manager', 'ListInhibitors')
	if daten is None:
		return ['logind nicht erreichbar']
	return [f'{wer} ({warum})' for was, wer, warum, modus, _uid, _pid in daten[0]
		if modus == 'block' and 'sleep' in was.split(':')]


def schlafdauer():
	return time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()


def main():
	geschlafen = schlafdauer()
	aus_seit = None		# monotone Zeit, seit der das Display aus ist
	frist = 0
	gemeldet = None
	while True:
		time.sleep(TAKT)
		jetzt = time.monotonic()
		konf = einstellungen()
		dauer = schlafdauer()
		if dauer > geschlafen + 1:
			print(f'aufgewacht nach {dauer - geschlafen:.0f} s Schlaf', flush=True)
			geschlafen = dauer
			aus_seit, frist = jetzt, konf['SCHLAF_NACH_WECKEN']
		if jetzt < ANLAUF or not display_aus():
			aus_seit = None
			continue
		if aus_seit is None:
			aus_seit, frist = jetzt, konf['SCHLAF_NACH_AUS']
		if frist <= 0 or jetzt - aus_seit < frist or am_kabel():
			continue
		hemmer = sperren()
		if hemmer:
			if hemmer != gemeldet:
				print('bleibe wach, gesperrt von: ' + ', '.join(hemmer), flush=True)
				gemeldet = hemmer
			continue
		gemeldet = None
		print(f'schlafe ein (Display seit {jetzt - aus_seit:.0f} s aus)', flush=True)
		subprocess.run(['systemctl', 'suspend'])
		# Scheitert der Schlaf (z. B. Treiber hält eine Wecksperre), nach der
		# kurzen Frist erneut versuchen
		aus_seit, frist = time.monotonic(), konf['SCHLAF_NACH_WECKEN']


if __name__ == '__main__':
	main()
