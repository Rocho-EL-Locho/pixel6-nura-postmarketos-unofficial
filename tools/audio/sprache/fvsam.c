// SPDX-License-Identifier: GPL-2.0
/*
 * fvsam – Sprachabstimmung (Fortemedia) für ein Gespräch aus Androids HANDSET.dat, HANDSFREE.dat und BLUETOOTH.dat holen (Pixel 6).
 *
 * Ruft libfvsam_prm_parser.so wie Androids audio_fortemedia_aoc.so auf (forte_init, get_tuning; REA 2026-12-17) und schreibt
 *   "FVS1", u32 Länge Senden, u32 Länge Empfang, u32 Länge Lautstärketabelle, u32 Stufen, u32 Zusatz, u32 MCPS, dann die Daten
 * nach stdout.   fvsam <Gerät: 0 Hörer, 32 Lautsprecher, 67/68 Bluetooth> <Bandbreite: 8000|16000|32000|48000>
 * Bau ohne NDK wie tools/audio/waves (bau.sh waves.c → fvsam.c), läuft mit qemu-aarch64 (scripts/export-klang.sh).
 */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long size_t;
int dprintf(int, const char *, ...); int atoi(const char *);
void *dlopen(const char *, int); void *dlsym(void *, const char *); char *dlerror(void);
long write(int, const void *, size_t); void _exit(int);

struct anfrage { u8 kunde, geraet, bedingung, richtung; u32 rate; };
struct antwort {
	const void *tx; u32 tx_n, p0;
	const void *rx; u32 rx_n, p1;
	const void *rx1; u32 rx1_n, p2;
	const void *stufen; u32 stufen_n, p3;
	u16 anzahl, p4; u32 zusatz;
	const void *stufen1; u32 stufen1_n; u16 p5, anzahl1; u32 p6, p7;
	u32 mcps, p8;
};
struct griff;
struct griff { const struct { int (*start)(struct griff *, const char *); int (*laden)(struct griff *, struct anfrage *, struct antwort *); } *ops; };

int main(int argc, char **argv)
{
	static struct antwort a;
	struct anfrage f = { 0, 0, 0, 2, 0 };
	struct griff *(*holen)(void), *h;
	void *l = dlopen("/vendor/lib64/libfvsam_prm_parser.so", 2);
	u32 kopf[7];
	int r;

	if (argc < 3)
		return 2;
	if (!l || !(holen = dlsym(l, "fvsam_parser_get_handle"))) {
		dprintf(2, "%s\n", dlerror());
		return 1;
	}
	h = holen();
	if (!h || (r = h->ops->start(h, "/vendor/etc/aoc/"))) {
		dprintf(2, "Parser startet nicht\n");
		return 1;
	}
	f.geraet = atoi(argv[1]);
	f.rate = atoi(argv[2]);
	r = h->ops->laden(h, &f, &a);
	dprintf(2, "Gerät %d, %u Hz: %d, senden %u, empfangen %u/%u, Tabelle %u/%u mit %u/%u Stufen, Zusatz %#x, MCPS %u\n", f.geraet, f.rate, r,
		a.tx_n, a.rx_n, a.rx1_n, a.stufen_n, a.stufen1_n, a.anzahl, a.anzahl1, a.zusatz, a.mcps);
	if (r)
		return 1;
	kopf[0] = 0x31535646; kopf[1] = a.tx_n; kopf[2] = a.rx_n; kopf[3] = a.stufen_n;
	kopf[4] = a.anzahl; kopf[5] = a.zusatz; kopf[6] = a.mcps;
	write(1, kopf, sizeof(kopf));
	write(1, a.tx, a.tx_n);
	write(1, a.rx, a.rx_n);
	write(1, a.stufen, a.stufen_n);
	_exit(0);
	return 0;
}
