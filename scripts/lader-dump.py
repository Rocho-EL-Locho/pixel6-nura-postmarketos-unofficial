#!/usr/bin/env python3
# Liest den Laderblock des MAX77759 (I²C-Adresse 0x69 an /dev/i2c-5, Register 0xB0–0xCF) roh, nur lesend.
# Wie lader.py: I2C_SLAVE_FORCE, weil der Kerneltreiber die Adresse hält.
import fcntl, os
fd = os.open('/dev/i2c-5', os.O_RDWR); fcntl.ioctl(fd, 0x0706, 0x69)
for r in range(0xB0, 0xD0):
    os.write(fd, bytes([r])); print(f'{r:02x}: {os.read(fd, 1)[0]:02x}')
