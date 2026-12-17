// SPDX-License-Identifier: GPL-2.0
/*
 * waves – Koeffizienten der Klangabstimmung „Waves MaxxAudio“ für den Lautsprecher berechnen (Pixel 6).
 *
 * Lässt Googles libmahalcontroller.so aus waves_preset.mps rechnen, mit derselben Aufruffolge wie Androids
 * audio_waves_aoc.so (waves_init, set_waves_tuning_from_sink, StereoDefault; REA 2026-12-17), und schreibt den
 * fertigen Block nach stdout. An den AoC schickt ihn oriole-klang. Läuft in einer kleinen bionic-Umgebung, ohne
 * Geräte und ohne Rechte; Bau ohne NDK: bau.sh
 *
 *   waves <Lautstärke 0..1> <Drehung 0|90|180|270> <Ausgabegerät> <Audiomodus> [bypass]
 *     Ausgabegerät: 1 Hörer, 2 Lautsprecher; Audiomodus wie Android: 0 normal, 1 Klingeln, 2 Gespräch
 */
typedef unsigned long size_t; typedef long ssize_t;
int dprintf(int, const char *, ...); int strcmp(const char *, const char *);
double atof(const char *); int atoi(const char *);
void *dlopen(const char *, int); void *dlsym(void *, const char *); char *dlerror(void);
ssize_t write(int, const void *, size_t); void _exit(int);

#define INSTANZ 1	/* audio_platform_configuration.xml: audio_waves_aoc.so argu="Sink=SPK:1" */
enum { LAUTSTAERKE = 0, DREHUNG = 1, BYPASS = 6, GERAET_UND_MODUS = 0x100 };	/* Kennungen für ma_set_data */

static int bloecke;

/* Rückruf: hier schickt Android die Daten an den AoC. 0 = angenommen */
static int block(void *h, unsigned instanz, const char *daten, unsigned n, void *antwort, unsigned *antwort_n, void *ctx)
{
	if (antwort_n)
		*antwort_n = 0;
	if (bloecke++ || instanz != INSTANZ)
		return 0;
	while (n) {
		ssize_t r = write(1, daten, n);

		if (r <= 0)
			return 1;
		daten += r;
		n -= r;
	}
	return 0;
}

#define F(name) if (!(ma_##name = dlsym(l, "ma_" #name))) { dprintf(2, "ma_" #name " fehlt\n"); return 1; }
#define PRUEFE(x) if (!((x) & 1)) { dprintf(2, "Fehler: %s\n", #x); return 1; }

int main(int argc, char **argv)
{
	void *l, *h = 0;
	static char ctx[4096];
	double lautstaerke;
	int drehung, aktion[2];
	char bypass;
	int (*ma_create)(void **, void *), (*ma_initialize)(void *, const char *, const char *, const char *, void *);
	int (*ma_set_data)(void *, int, int, const void *, int), (*ma_flush)(void *, int);
	int (*ma_wait_for_flush)(void *, int), (*ma_on_dsp_wakeup)(void *, int);

	if (argc < 5) {
		dprintf(2, "waves <Lautstärke> <Drehung> <Ausgabegerät> <Audiomodus> [bypass]\n");
		return 2;
	}
	lautstaerke = atof(argv[1]);
	drehung = atoi(argv[2]);
	aktion[0] = atoi(argv[3]);
	aktion[1] = atoi(argv[4]);
	bypass = argc > 5 && !strcmp(argv[5], "bypass");
	l = dlopen("/vendor/lib64/libmahalcontroller.so", 2);
	if (!l) {
		dprintf(2, "dlopen: %s\n", dlerror());
		return 1;
	}
	F(create) F(initialize) F(set_data) F(flush) F(wait_for_flush) F(on_dsp_wakeup)
	PRUEFE(ma_create(&h, ctx));
	PRUEFE(ma_initialize(h, "/vendor/etc/waves_preset.mps", "", "/vendor/etc/waves_config.ini", block));
	PRUEFE(ma_wait_for_flush(h, INSTANZ));
	PRUEFE(ma_on_dsp_wakeup(h, INSTANZ));
	PRUEFE(ma_set_data(h, INSTANZ, BYPASS, &bypass, 1));
	PRUEFE(ma_set_data(h, INSTANZ, LAUTSTAERKE, &lautstaerke, 8));
	PRUEFE(ma_set_data(h, INSTANZ, DREHUNG, &drehung, 4));
	PRUEFE(ma_set_data(h, INSTANZ, GERAET_UND_MODUS, aktion, 8));
	PRUEFE(ma_flush(h, INSTANZ));
	PRUEFE(ma_wait_for_flush(h, INSTANZ));
	if (bloecke != 1)
		dprintf(2, "%d Blöcke statt einem\n", bloecke);
	_exit(bloecke != 1);
	return 1;
}
