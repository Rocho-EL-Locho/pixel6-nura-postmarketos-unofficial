#!/usr/bin/python3
# oriole-einschlafen – Pixel 6 (S.1c): schlafen, sobald das Display aus ist (wie Android)
#
# gsd-power schläft erst nach 15 min Leerlauf ein; nach jedem Hintergrund-Wecken
# (WLAN, Wecker) blieb das Handy dann wieder ≥ 15 min wach. Dieser Dienst schickt
# das Handy im Akkubetrieb schlafen, wenn das Display
#   - nach dem Aufwachen aus bleibt (Hintergrund-Wecken): nach SCHLAF_NACH_WECKEN s,
#   - vom Nutzer/Leerlauf ausgeschaltet wurde:            nach SCHLAF_NACH_AUS s,
# außer ein Programm hält eine logind-Sperre („sleep“, block; z. B. offene SSH-Sitzung,
# Medienwiedergabe über gnome-session). Am Kabel nie (wie gsd-power; zum Testen
# SCHLAF_AM_KABEL=ja).
# Einstellungen in /etc/oriole-s2idle.conf (0 = aus), Notschalter:
#   systemctl mask --now oriole-einschlafen.service
import json
import os
import subprocess
import time

KONF = '/etc/oriole-s2idle.conf'
# Marken des Sleep-Hooks (/usr/lib/systemd/system-sleep/oriole-s2idle): „schläft“
# besteht von pre bis post, „aufgewacht“ wird bei post neu geschrieben
SCHLAEFT = '/run/oriole-schlaeft'
AUFGEWACHT = '/run/oriole-aufgewacht'
TAKT = 2
ANLAUF = 120		# s nach dem Start: nie (Phosh startet, Display-Zustand unklar)


def einstellungen():
	werte = {'SCHLAF_NACH_WECKEN': 20, 'SCHLAF_NACH_AUS': 60, 'SCHLAF_AM_KABEL': 'nein'}
	try:
		with open(KONF) as f:
			for zeile in f:
				schluessel, _, wert = zeile.partition('=')
				schluessel = schluessel.strip()
				wert = wert.split('#')[0].strip().strip('"')
				if schluessel not in werte:
					continue
				if isinstance(werte[schluessel], str):
					werte[schluessel] = wert
				else:
					try:
						werte[schluessel] = int(wert)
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


def schlaf_laeuft():
	# Zwischen pre- und post-Hook nichts entscheiden: nach dem Auftauen läuft der
	# Dienst kurz vor dem post-Hook (und vor dem Hochzählen von suspend_stats).
	# Eine liegengebliebene Marke (systemd-sleep abgestürzt) zählt nur, solange
	# systemd-suspend.service noch läuft.
	if not os.path.exists(SCHLAEFT):
		return False
	r = subprocess.run(['systemctl', 'show', '-p', 'ActiveState', '--value', 'systemd-suspend.service'],
			   capture_output=True, text=True)
	return r.stdout.strip() in ('activating', 'active', 'deactivating')	# Oneshot: „activating“


def wachmarke():
	try:
		return os.stat(AUFGEWACHT).st_mtime_ns
	except OSError:
		return 0


def schlafversuche():
	# Nur fürs Protokoll: gelungene/gescheiterte Schlafversuche. (Auf gs101 läuft
	# CLOCK_MONOTONIC im s2idle weiter – kein Leerlaufzustand mit enter_s2idle,
	# also kein tick_freeze –, Aufwachen lässt sich nicht über die Uhren erkennen.)
	werte = []
	for zaehler in ('success', 'fail'):
		with open(f'/sys/power/suspend_stats/{zaehler}') as f:
			werte.append(int(f.read()))
	return tuple(werte)


def main():
	versuche = schlafversuche()
	marke = wachmarke()
	aus_seit = None		# monotone Zeit, seit der das Display aus ist
	frist = 0
	gemeldet = None
	while True:
		time.sleep(TAKT)
		jetzt = time.monotonic()
		konf = einstellungen()
		if schlaf_laeuft():
			continue
		if wachmarke() != marke:
			marke = wachmarke()
			neu = schlafversuche()
			print(f'aufgewacht (Schlaf +{neu[0] - versuche[0]}, gescheitert +{neu[1] - versuche[1]})',
			      flush=True)
			versuche = neu
			aus_seit, frist = jetzt, konf['SCHLAF_NACH_WECKEN']
		if jetzt < ANLAUF or not display_aus():
			aus_seit = None
			continue
		if aus_seit is None:
			aus_seit, frist = jetzt, konf['SCHLAF_NACH_AUS']
		if frist <= 0 or jetzt - aus_seit < frist or (konf['SCHLAF_AM_KABEL'] != 'ja' and am_kabel()):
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
		# Bis der Schlaf beginnt, vergehen einige Sekunden; danach erkennt die
		# Wachmarke das Aufwachen (auch nach einem gescheiterten Versuch, z. B. wegen
		# einer bcmdhd-Wecksperre) und es wird erneut SCHLAF_NACH_WECKEN gewartet.
		# Lehnt logind ab, gilt die Frist ebenso.
		aus_seit, frist = time.monotonic(), konf['SCHLAF_NACH_WECKEN']


if __name__ == '__main__':
	main()
