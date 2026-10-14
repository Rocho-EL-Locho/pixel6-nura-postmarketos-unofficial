// SPDX-License-Identifier: GPL-2.0
/* preload-exec – setzt LD_PRELOAD innerhalb der bionic-Chroot und startet das Programm
 * (Pixel 6, lokal). Aufruf: preload-exec <lib.so> <programm> [argumente…] */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	if (argc < 3) {
		fprintf(stderr, "Aufruf: %s <lib.so> <programm> [args]\n", argv[0]);
		return 2;
	}
	setenv("LD_PRELOAD", argv[1], 1);
	execv(argv[2], argv + 2);
	perror("execv");
	return 1;
}
