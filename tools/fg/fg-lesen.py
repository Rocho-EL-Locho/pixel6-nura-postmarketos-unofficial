#!/usr/bin/env python3
# fg-lesen.py [n] [abstand_s]: Alarm-Register des Akku-Messchips (MAX77759-FG = MAX1720x-Kern, I²C 0x36) lesen.
# Nur lesend, je Register eine I²C_RDWR-Transaktion (der Kerneltreiber greift parallel zu, siehe CLAUDE.md).
# Zeigt STATUS (Alarmbits), die Schwellen VALRT/TALRT/SALRT/IALRT, CONFIG/CONFIG2 und RepSOC; mit n > 1
# zusätzlich, wie oft der IRQ des Treibers (max170xx_battery in /proc/interrupts) zwischen zwei Lesungen kam.
import ctypes, fcntl, glob, os, sys, time

ADRESSE = 0x36
BUS = '/dev/i2c-' + os.path.basename(glob.glob('/sys/bus/i2c/devices/*-0036')[0]).split('-')[0]
I2C_RDWR, I2C_M_RD = 0x0707, 0x0001
REGS = [('STATUS', 0x00), ('VALRT', 0x01), ('TALRT', 0x02), ('SALRT', 0x03), ('RepSOC', 0x06),
	('Temp', 0x08), ('Current', 0x0A), ('CONFIG', 0x1D), ('IALRT', 0xB4), ('CONFIG2', 0xBB)]
STATUS_BITS = {1: 'POR', 2: 'Imn', 3: 'Bst', 6: 'Imx', 7: 'dSOCi', 8: 'Vmn', 9: 'Tmn', 10: 'Smn', 11: 'Bi',
	       12: 'Vmx', 13: 'Tmx', 14: 'Smx', 15: 'Br'}


class Msg(ctypes.Structure):
	_fields_ = [('addr', ctypes.c_uint16), ('flags', ctypes.c_uint16),
		    ('len', ctypes.c_uint16), ('buf', ctypes.POINTER(ctypes.c_uint8))]


class Rdwr(ctypes.Structure):
	_fields_ = [('msgs', ctypes.POINTER(Msg)), ('nmsgs', ctypes.c_uint32)]


def lesen16(fd, reg):
	a, d = (ctypes.c_uint8 * 1)(reg), (ctypes.c_uint8 * 2)()
	msgs = (Msg * 2)(Msg(ADRESSE, 0, 1, a), Msg(ADRESSE, I2C_M_RD, 2, d))
	fcntl.ioctl(fd, I2C_RDWR, Rdwr(msgs, 2))
	return d[0] | d[1] << 8


def irq_zahl():
	for z in open('/proc/interrupts'):
		if 'max170xx_battery' in z:
			return sum(int(x) for x in z.split()[1:9] if x.isdigit())
	return -1


def main():
	n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
	abstand = float(sys.argv[2]) if len(sys.argv) > 2 else 2
	fd = os.open(BUS, os.O_RDWR)
	alt = irq_zahl()
	for i in range(n):
		w = {name: lesen16(fd, reg) for name, reg in REGS}
		bits = ','.join(t for b, t in STATUS_BITS.items() if w['STATUS'] >> b & 1)
		neu = irq_zahl()
		print(f"{time.strftime('%T')} " + ' '.join(f'{k}=0x{v:04x}' for k, v in w.items())
		      + f" [{bits}] RepSOC {w['RepSOC'] / 256:.2f} % IRQ +{neu - alt}", flush=True)
		alt = neu
		if i + 1 < n:
			time.sleep(abstand)


main()
