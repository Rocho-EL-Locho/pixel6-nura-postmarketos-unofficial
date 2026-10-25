#!/usr/bin/python3
# lader.py – Pixel 6 (S.2-Messungen): Lader MAX77759 per i2c ein-/ausschalten
#
# Mit „aus“ (CHG_CNFG_00.MODE = 0, Buck aus) läuft das Handy am USB-Kabel aus dem
# Akku – USB-Daten (SSH) bleiben, und der Akkustrom (max170xx current_now /
# charge_counter) zeigt den ganzen Verbrauch. „an“ stellt Lader + Buck (MODE 5)
# wieder her; Kabel ab/an tut das ebenso (Treiber schreibt den Modus neu).
# Aufruf als root: lader.py status|aus|an
import fcntl
import glob
import os
import sys

# Busnummer ändert sich mit den aktiven I2C-Bussen (seit K.6: 5 statt 1) → am Gerätenamen suchen
ADRESSE, CNFG_00 = 0x69, 0xB9
BUS = '/dev/i2c-' + os.path.basename(glob.glob('/sys/bus/i2c/devices/*-0069')[0]).split('-')[0]
I2C_SLAVE_FORCE = 0x0706
MODI = {0x0: 'aus', 0x4: 'nur Buck', 0x5: 'Lader+Buck', 0xA: 'OTG'}


def lesen(fd):
	os.write(fd, bytes([CNFG_00]))
	return os.read(fd, 1)[0]


def main():
	befehl = sys.argv[1] if len(sys.argv) > 1 else 'status'
	fd = os.open(BUS, os.O_RDWR)
	fcntl.ioctl(fd, I2C_SLAVE_FORCE, ADRESSE)	# Treiber hält die Adresse
	wert = lesen(fd)
	if befehl in ('aus', 'an'):
		modus = 0x0 if befehl == 'aus' else 0x5
		os.write(fd, bytes([CNFG_00, (wert & 0xF0) | modus]))
		wert = lesen(fd)
	print(f'CHG_CNFG_00 = 0x{wert:02x} (Modus {MODI.get(wert & 0xF, hex(wert & 0xF))})')


if __name__ == '__main__':
	main()
