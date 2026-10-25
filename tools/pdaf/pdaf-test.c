/*
 * Probelauf von Googles libgoog_pdaf2_core.so (Pixel-6-Kamera-HAL) mit einem
 * aufgenommenen PD-Bild der Hauptkamera GN1 (Kamera K.6e). Strukturen und
 * HAL-Werte: docs/kamera/k6/2026-10-25-k6e-pdaf-abi.md.
 *
 * Aufruf (Bionic, über linker64 der GPS-Umgebung):
 *   pdaf-test <libgoog_pdaf2_core.so> <pd-datei> <offset> voll|bin <dcc.bin> <linse-logisch> <n>
 * pd-datei ab offset: PD-Zeilen dicht gepackt (RAW10, L/R pixelweise),
 * dcc.bin: 48 float Steigung + 48 float Versatz (8 x 6, Typ „Normal“).
 */
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { uint8_t b[0x288]; } PdafInit;
typedef struct { uint8_t b[0x130]; } PdafFrameInput;
typedef struct {			/* 0x80, nach AAPCS64 als Zeiger übergeben */
	float *disparity1;		/* 0x00 */
	float *confidence1;		/* 0x08 */
	float *unused10;		/* 0x10 */
	float *defocus1;		/* 0x18 */
	uint64_t r20;			/* 0x20 */
	uint32_t n1, r2c;		/* 0x28 Kapazität = Kachelzahl */
	float *disparity2;		/* 0x30 */
	float *confidence2;		/* 0x38 */
	float *unused40;		/* 0x40 */
	float *defocus2;		/* 0x48 */
	uint64_t r50;			/* 0x50 */
	uint32_t n2, r5c;		/* 0x58, 0 = aus */
	float *debug;			/* 0x60 Pflicht */
	uint32_t ndebug, r6c;		/* 0x68 = 40 */
	void *dump;			/* 0x70 */
	uint32_t ndump, r7c;		/* 0x78 = 0 */
} PdafApiOutput;
_Static_assert(sizeof(PdafApiOutput) == 0x80, "PdafApiOutput");

#define F32(s, o) (*(float *)((s)->b + (o)))
#define I32(s, o) (*(int32_t *)((s)->b + (o)))
#define U8(s, o)  (*(uint8_t *)((s)->b + (o)))
#define PTR(s, o) (*(void **)((s)->b + (o)))

typedef void *(*init_fn)(const PdafInit *, const PdafInit *);
typedef int (*frame_fn)(void *, const PdafFrameInput *, PdafApiOutput *);
typedef void (*destroy_fn)(void *);
typedef void (*loglevel_fn)(int);

static void *lade(const char *pfad, size_t *n)
{
	FILE *f = fopen(pfad, "rb");
	void *p;

	if (!f)
		return NULL;
	fseek(f, 0, SEEK_END);
	*n = ftell(f);
	fseek(f, 0, SEEK_SET);
	p = malloc(*n);
	if (fread(p, 1, *n, f) != *n) {
		free(p);
		p = NULL;
	}
	fclose(f);
	return p;
}

int main(int argc, char **argv)
{
	if (argc < 8) {
		fprintf(stderr, "Aufruf: %s lib pd offset voll|bin dcc linse n\n", argv[0]);
		return 2;
	}
	const int bin = !strcmp(argv[4], "bin");
	const int lens = atoi(argv[6]), n = atoi(argv[7]);
	/* PD-Strom: Voll 4064 x 768, 2x2 2016 x 384; pd_frame = Paare je Zeile */
	const int pdw = bin ? 1008 : 2032, pdh = bin ? 384 : 768;
	size_t npd, ndcc;
	uint8_t *pd = lade(argv[2], &npd);
	float *dcc = lade(argv[5], &ndcc);
	size_t off = strtoul(argv[3], NULL, 0);

	if (!pd || !dcc || ndcc != 96 * sizeof(float) ||
	    off + (size_t)pdw * 2 * pdh * 5 / 4 > npd) {
		fprintf(stderr, "Eingaben passen nicht\n");
		return 1;
	}

	void *lib = dlopen(argv[1], RTLD_NOW);
	if (!lib) {
		fprintf(stderr, "dlopen: %s\n", dlerror());
		return 1;
	}
	init_fn pinit = (init_fn)dlsym(lib, "PdafInitialize");
	frame_fn pframe = (frame_fn)dlsym(lib, "PdafFrameToDefocus");
	destroy_fn pdestroy = (destroy_fn)dlsym(lib, "PdafDestroy");
	loglevel_fn plog = (loglevel_fn)dlsym(lib, "PdafSetLogLevel");
	if (!pinit || !pframe || !pdestroy) {
		fprintf(stderr, "Symbole fehlen\n");
		return 1;
	}
	if (plog && getenv("PDAF_LOG"))
		plog(atoi(getenv("PDAF_LOG")));

	static PdafInit in;
	I32(&in, 0x00) = 324;			/* infinity logical (HAL) */
	I32(&in, 0x04) = 0;			/* macro logical */
	I32(&in, 0x08) = 416;			/* infinity physical: AF-Kalibrierung (K.6d) */
	I32(&in, 0x0c) = 3443;			/* macro physical */
	I32(&in, 0x10) = bin ? 2 : 1;		/* sensor_downsample_factor */
	I32(&in, 0x14) = 1;			/* calibration_strategy: Versatzkarte da */
	PTR(&in, 0x20) = dcc;			/* Steigung */
	I32(&in, 0x28) = 8;
	I32(&in, 0x2c) = 6;
	PTR(&in, 0x30) = dcc + 48;		/* Versatz */
	I32(&in, 0x38) = 8;
	I32(&in, 0x3c) = 6;
	I32(&in, 0x50) = pdw;			/* pd_frame_width (Paare) */
	I32(&in, 0x54) = pdh;
	U8(&in, 0x60) = 1;			/* RAW10 gepackt */
	I32(&in, 0x64) = 2032;			/* pd_sensor: Voll-PD 4064/2 x 3072/4 */
	I32(&in, 0x68) = 768;
	F32(&in, 0x6c) = 0.1f;			/* actuator_sensitivity */
	I32(&in, 0x70) = 1;			/* kNagual_4Sum */
	I32(&in, 0x74) = (int32_t)0xae3275a9;
	I32(&in, 0x78) = 1;			/* lens_type */
	I32(&in, 0x80) = 1;			/* pd_format */
	*(int64_t *)(in.b + 0x268) = -1;
	I32(&in, 0x270) = -1;
	F32(&in, 0x274) = -1.0f;
	F32(&in, 0x278) = -1.0f;

	void *h = pinit(&in, &in);
	fprintf(stderr, "PdafInitialize -> %p\n", h);
	if (!h)
		return 1;

	static PdafFrameInput fi;
	PTR(&fi, 0x00) = pd + off;
	I32(&fi, 0x08) = -1;
	I32(&fi, 0x40) = -1;
	I32(&fi, 0x44) = n;
	I32(&fi, 0x48) = n;
	F32(&fi, 0x4c) = 0.25f;			/* ROI: mittleres Viertel */
	F32(&fi, 0x50) = 0.25f;
	F32(&fi, 0x54) = 0.75f;
	F32(&fi, 0x58) = 0.75f;
	I32(&fi, 0x5c) = 1;
	U8(&fi, 0x61) = 1;			/* prepend_unbinned */
	I32(&fi, 0xd0) = 30;			/* sensor_fps */
	I32(&fi, 0xd4) = lens;			/* lens_position_logical */
	F32(&fi, 0xd8) = 8.0f;			/* total_sensor_gain */
	F32(&fi, 0xdc) = 20e6f;			/* exposure_time_ns */
	F32(&fi, 0xe4) = 0.0f;			/* brightness_value */
	F32(&fi, 0xe8) = -1.0f;
	I32(&fi, 0xec) = 2;
	I32(&fi, 0xf8) = 0;			/* focus_mode: Foto-Vorschau */
	I32(&fi, 0xfc) = 1;			/* disparity_estimation_mode */
	F32(&fi, 0x110) = 1.0f;
	*(int64_t *)(fi.b + 0x120) = -1;

	const int kacheln = n * n;
	float *disp = calloc(kacheln, sizeof(float));
	float *conf = calloc(kacheln, sizeof(float));
	float *defo = calloc(kacheln, sizeof(float));
	static float dbg[40];
	PdafApiOutput o = {
		.disparity1 = disp, .confidence1 = conf, .defocus1 = defo, .n1 = kacheln,
		.debug = dbg, .ndebug = 40,
	};

	int r = pframe(h, &fi, &o);
	fprintf(stderr, "PdafFrameToDefocus -> %d\n", r);
	for (int i = 0; i < kacheln; i++)
		printf("Kachel %2d (%d,%d): Disparität %8.3f Konfidenz %8.1f Defokus %8.1f\n",
		       i, i % n, i / n, disp[i], conf[i], defo[i]);
	printf("Debug:");
	for (int i = 0; i < 40; i++)
		printf(" %.3g", dbg[i]);
	printf("\n");

	pdestroy(h);
	return r;
}
