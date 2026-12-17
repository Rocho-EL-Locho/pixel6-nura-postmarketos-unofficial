#!/usr/bin/python3 -I
"""haptik.py – Vibration zum Fingerabdruck wie Android 17 auf dem Pixel 6.

  haptik.py entsperrt | fremd | schritt      zum Ausprobieren (root)

Aus dem Stock-Abbild gelesen: SystemUI spielt beim Entsperren per Biometrie MSDLToken.UNLOCK und bei einem fremden
Finger MSDLToken.FAILURE (msdl, MSDLRepositoryImpl), die Einstellungen je Anlernschritt EFFECT_CLICK
(UdfpsEnrollProgressBarDrawable). Beim bloßen Auflegen vibriert Android nur mit TalkBack.
Stärken wie Pixels Vibrations-HAL (cs40l25), siehe docs/bedienung/2026-12-14-zurueck-geste.md.
"""
import math, struct, sys

VIB = "/sys/class/leds/vibrator"
KAL = "/var/lib/oriole/haptik.cal"	# Werkskalibrierung des Motors (persist, kopiert vom Gerätepaket)
KLICK, TICK, FOLGE = 2, 9, 65534	# Wellenform-Plätze; 65534 = zusammengesetzte Folge (CS40L2X_INDEX_PBQ)


def f32(x):
	return struct.unpack("<f", struct.pack("<f", x))[0]


def bereiche():
	b = {"v_click": (5, 95), "v_tick": (5, 100)}
	try:
		with open(KAL) as f:
			for z in f:
				k, _, w = z.partition(":")
				if k.strip() in b:
					b[k.strip()] = tuple(int(x) for x in w.split())
	except (OSError, ValueError):
		pass
	return b


def laut(platz, staerke):
	"""Vibrator::intensityToVolLevel"""
	u, o = bereiche()["v_tick" if platz == TICK else "v_click"]
	return math.floor(f32(staerke * (o - u)) + 0.5) + u


def folge(*teile):
	"""(Platz, Stärke) und Pausen in ms → Text für cp_trigger_queue"""
	return ",".join(f"{t[0]}.{laut(*t)}" if isinstance(t, tuple) else str(t) for t in teile)


# Name → (Text der Folge oder None, Platz, cp_dig_scale, Dauer in ms bis zum Abschalten)
def muster():
	klick = laut(KLICK, f32(0.7 * 0.7))	# EFFECT_CLICK, Stärke MEDIUM
	return {
		"entsperrt": (folge((TICK, 1.0), 52, (KLICK, 1.0)), FOLGE, 0, 130),
		"fremd": (folge((KLICK, 1.0), 114, (KLICK, 1.0), 114, (KLICK, 1.0)), FOLGE, 0, 320),
		"schritt": (None, KLICK, math.floor(f32(-20 * math.log10(klick / 100) * 8) + 0.5), 60),
	}


def schreib(datei, wert):
	with open(f"{VIB}/{datei}", "w") as f:
		f.write(str(wert))


def spielen(name, spaeter):
	"""spaeter(ms, funktion) ruft nach der Wirkdauer zum Aufräumen auf"""
	text, platz, stufe, ms = muster()[name]
	try:
		with open(f"{VIB}/device/dig_scale") as f:
			vorher = f.read().strip()
		schreib("device/dig_scale", 0)
		if text:
			schreib("device/cp_trigger_queue", text)
		schreib("device/cp_trigger_index", platz)
		schreib("device/cp_dig_scale", stufe)
		schreib("brightness", 1)
	except OSError as e:
		print("Haptik:", e, file=sys.stderr, flush=True)
		return

	def aus():
		try:
			schreib("brightness", 0)
			schreib("device/cp_trigger_index", 0)
			schreib("device/dig_scale", vorher)
		except OSError as e:
			print("Haptik:", e, file=sys.stderr, flush=True)
		return False
	spaeter(ms, aus)


if __name__ == "__main__":
	import time
	if len(sys.argv) != 2 or sys.argv[1] not in muster():
		sys.exit(__doc__)
	print(muster()[sys.argv[1]])
	spielen(sys.argv[1], lambda ms, f: (time.sleep(ms / 1000), f()))
