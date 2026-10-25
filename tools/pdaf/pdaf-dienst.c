/*
 * PDAF-Dienst: führt Googles libgoog_pdaf2_core.so (Pixel-6-Kamera-HAL) für
 * libcamera aus. Bionic-Programm (NDK), Protokoll in pdaf-protokoll.h,
 * Strukturen und HAL-Werte in docs/kamera/k6/2026-10-25-k6e-pdaf-abi.md.
 * Lokal für das Pixel 6 (Kamera K.6e), nicht für upstream.
 *
 *   pdaf-dienst <libgoog_pdaf2_core.so> [socket-pfad]
 *
 * Mit systemd-Socket-Aktivierung (LISTEN_FDS=1) kommt der lauschende Socket als
 * fd 3, der Dienst endet nach 60 s ohne Verbindung. Ohne Aktivierung bindet er
 * an den Pfad (zum Testen) und läuft weiter. Jede Verbindung hat ihre eigene
 * PDAF-Instanz (PDAF_START), Lese-/Schreibgrenze je Verbindung 1 s.
 */
#include <dlfcn.h>
#include <errno.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#include "pdaf-protokoll.h"

#define MAX_NUTZER 4

typedef struct { uint8_t b[0x288]; } PdafInit;
typedef struct { uint8_t b[0x130]; } PdafFrameInput;
typedef struct {			/* 0x80, nach AAPCS64 als Zeiger übergeben */
	float *disparity1, *confidence1, *unused10, *defocus1;
	uint64_t r20;
	uint32_t n1, r2c;		/* Kapazität = Kachelzahl */
	float *disparity2, *confidence2, *unused40, *defocus2;
	uint64_t r50;
	uint32_t n2, r5c;		/* 0 = aus */
	float *debug;			/* Pflicht */
	uint32_t ndebug, r6c;		/* 40 */
	void *dump;
	uint32_t ndump, r7c;
} PdafApiOutput;
_Static_assert(sizeof(PdafApiOutput) == 0x80, "PdafApiOutput");

#define F32(s, o) (*(float *)((s)->b + (o)))
#define I32(s, o) (*(int32_t *)((s)->b + (o)))
#define U8(s, o)  (*(uint8_t *)((s)->b + (o)))
#define PTR(s, o) (*(void **)((s)->b + (o)))

static void *(*pdaf_init)(const PdafInit *, const PdafInit *);
static int (*pdaf_bild)(void *, const PdafFrameInput *, PdafApiOutput *);
static void (*pdaf_ende)(void *);

struct nutzer {
	int fd;
	void *pdaf;			/* Instanz von PdafInitialize */
	uint32_t pd_breite, pd_hoehe;
	float dcc[2 * PDAF_MAX_DCC];	/* bleibt, solange die Instanz lebt */
};

static uint8_t pd[PDAF_MAX_PD];
static float werte[3 * PDAF_MAX_KACHELN];

static double jetzt_ms(void)
{
	struct timespec t;

	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec * 1e3 + t.tv_nsec / 1e6;
}

static bool lies_alles(int fd, void *p, size_t n)
{
	uint8_t *b = p;

	while (n) {
		ssize_t r = read(fd, b, n);
		if (r < 0 && errno == EINTR)
			continue;
		if (r <= 0)
			return false;
		b += r;
		n -= r;
	}
	return true;
}

static bool schreib_alles(int fd, const void *p, size_t n)
{
	const uint8_t *b = p;

	while (n) {
		ssize_t r = write(fd, b, n);
		if (r < 0 && errno == EINTR)
			continue;
		if (r <= 0)
			return false;
		b += r;
		n -= r;
	}
	return true;
}

static void beende(struct nutzer *u)
{
	if (u->pdaf)
		pdaf_ende(u->pdaf);
	u->pdaf = NULL;
}

/* Instanz wie die HAL anlegen (G:0xfd5cf0) */
static int starte(struct nutzer *u, const struct pdaf_anfrage *a)
{
	static PdafInit in;
	const uint32_t felder = a->dcc_breite * a->dcc_hoehe;

	beende(u);
	memset(&in, 0, sizeof(in));
	I32(&in, 0x00) = 324;			/* infinity logical (HAL) */
	I32(&in, 0x04) = 0;			/* macro logical */
	I32(&in, 0x08) = a->unendlich_dac;	/* infinity/macro physical */
	I32(&in, 0x0c) = a->makro_dac;
	I32(&in, 0x10) = a->downsample;		/* sensor_downsample_factor */
	I32(&in, 0x14) = a->dcc_versatz ? 1 : 0;	/* calibration_strategy */
	PTR(&in, 0x20) = u->dcc;
	I32(&in, 0x28) = a->dcc_breite;
	I32(&in, 0x2c) = a->dcc_hoehe;
	if (a->dcc_versatz) {
		PTR(&in, 0x30) = u->dcc + felder;
		I32(&in, 0x38) = a->dcc_breite;
		I32(&in, 0x3c) = a->dcc_hoehe;
	}
	I32(&in, 0x50) = a->pd_breite;		/* pd_frame_width (Paare) */
	I32(&in, 0x54) = a->pd_hoehe;
	U8(&in, 0x60) = 1;			/* RAW10 gepackt */
	I32(&in, 0x64) = a->pd_sensor_breite;
	I32(&in, 0x68) = a->pd_sensor_hoehe;
	F32(&in, 0x6c) = 0.1f;			/* actuator_sensitivity */
	I32(&in, 0x70) = 1;			/* camera_id kNagual_4Sum */
	I32(&in, 0x74) = (int32_t)0xae3275a9;	/* Produkt-ID, nur Log */
	I32(&in, 0x78) = 1;			/* lens_type */
	I32(&in, 0x80) = 1;			/* pd_format */
	*(int64_t *)(in.b + 0x268) = -1;
	I32(&in, 0x270) = -1;
	F32(&in, 0x274) = -1.0f;
	F32(&in, 0x278) = -1.0f;

	u->pdaf = pdaf_init(&in, &in);
	if (!u->pdaf)
		return -1;
	u->pd_breite = a->pd_breite;
	u->pd_hoehe = a->pd_hoehe;
	return 0;
}

/* Ein PD-Bild auswerten wie die HAL (G:0xfda040), Gitter n x n */
static int rechne(struct nutzer *u, const struct pdaf_anfrage *a)
{
	static PdafFrameInput fi;
	static float dbg[40];
	const uint32_t n = a->kacheln * a->kacheln;

	memset(&fi, 0, sizeof(fi));
	PTR(&fi, 0x00) = pd;
	I32(&fi, 0x08) = -1;			/* kein dma-buf */
	I32(&fi, 0x40) = -1;
	I32(&fi, 0x44) = a->kacheln;
	I32(&fi, 0x48) = a->kacheln;
	F32(&fi, 0x4c) = a->links;
	F32(&fi, 0x50) = a->oben;
	F32(&fi, 0x54) = a->rechts;
	F32(&fi, 0x58) = a->unten;
	I32(&fi, 0x5c) = 1;			/* roi_type */
	U8(&fi, 0x61) = 1;			/* prepend_unbinned */
	I32(&fi, 0xd0) = a->fps;
	I32(&fi, 0xd4) = a->linse_logisch;
	F32(&fi, 0xd8) = a->verstaerkung;
	F32(&fi, 0xdc) = a->belichtung_ns;
	F32(&fi, 0xe4) = a->helligkeit_bv;
	F32(&fi, 0xe8) = -1.0f;
	I32(&fi, 0xec) = 2;
	/* stats_process_algo wie die HAL: 2 bei ROI-Typ 1, BV > -0,39, ROI > 12 % */
	I32(&fi, 0xf0) = a->helligkeit_bv > -0.39f &&
			 a->rechts - a->links > 0.12f && a->unten - a->oben > 0.12f ? 2 : 0;
	I32(&fi, 0xf8) = 0;			/* focus_mode: Foto-Vorschau */
	I32(&fi, 0xfc) = 1;			/* disparity_estimation_mode */
	F32(&fi, 0x110) = 1.0f;
	*(int64_t *)(fi.b + 0x120) = -1;

	PdafApiOutput o;
	memset(&o, 0, sizeof(o));
	o.disparity1 = werte;
	o.confidence1 = werte + n;
	o.defocus1 = werte + 2 * n;
	o.n1 = n;
	o.debug = dbg;
	o.ndebug = 40;
	return pdaf_bild(u->pdaf, &fi, &o);
}

/* Eine Anfrage lesen und beantworten; false: Verbindung schließen. */
static bool bediene(struct nutzer *u)
{
	struct pdaf_anfrage a;
	struct pdaf_antwort w = { .magie = PDAF_MAGIE, .rc = -1 };
	uint32_t n = 0;

	if (!lies_alles(u->fd, &a, sizeof(a)) || a.magie != PDAF_MAGIE)
		return false;

	double t0 = jetzt_ms();
	if (a.art == PDAF_START) {
		const size_t felder = (size_t)a.dcc_breite * a.dcc_hoehe;
		if (!felder || felder > PDAF_MAX_DCC || !a.pd_breite || !a.pd_hoehe ||
		    !a.downsample ||
		    (size_t)a.pd_breite * 2 * a.pd_hoehe * 5 / 4 > PDAF_MAX_PD)
			return false;
		if (!lies_alles(u->fd, u->dcc, felder * (a.dcc_versatz ? 2 : 1) * sizeof(float)))
			return false;
		w.rc = starte(u, &a);
	} else if (a.art == PDAF_BILD) {
		const size_t groesse = (size_t)u->pd_breite * 2 * u->pd_hoehe * 5 / 4;
		if (!u->pdaf || !a.kacheln || a.kacheln * a.kacheln > PDAF_MAX_KACHELN)
			return false;
		if (!lies_alles(u->fd, pd, groesse))
			return false;
		w.rc = rechne(u, &a);
		if (!w.rc)
			n = a.kacheln * a.kacheln;
	} else {
		return false;
	}
	w.kacheln = n;
	w.dauer_ms = jetzt_ms() - t0;

	if (!schreib_alles(u->fd, &w, sizeof(w)))
		return false;
	/* Tripel je Kachel: Disparität, Konfidenz, Defokus */
	for (uint32_t i = 0; i < n; i++) {
		const float t[3] = { werte[i], werte[n + i], werte[2 * n + i] };
		if (!schreib_alles(u->fd, t, sizeof(t)))
			return false;
	}
	return true;
}

int main(int argc, char **argv)
{
	if (argc < 2) {
		fprintf(stderr, "Aufruf: %s <libgoog_pdaf2_core.so> [socket-pfad]\n", argv[0]);
		return 2;
	}

	void *h = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
	if (!h) {
		fprintf(stderr, "pdaf-dienst: %s\n", dlerror());
		return 1;
	}
	pdaf_init = dlsym(h, "PdafInitialize");
	pdaf_bild = dlsym(h, "PdafFrameToDefocus");
	pdaf_ende = dlsym(h, "PdafDestroy");
	if (!pdaf_init || !pdaf_bild || !pdaf_ende) {
		fprintf(stderr, "pdaf-dienst: Funktionen fehlen\n");
		return 1;
	}

	int lausch;
	bool aktiviert = getenv("LISTEN_FDS") && atoi(getenv("LISTEN_FDS")) == 1;
	if (aktiviert) {
		lausch = 3;
	} else {
		if (argc < 3) {
			fprintf(stderr, "pdaf-dienst: ohne Socket-Aktivierung Pfad angeben\n");
			return 2;
		}
		struct sockaddr_un sa;
		memset(&sa, 0, sizeof(sa));
		sa.sun_family = AF_UNIX;
		snprintf(sa.sun_path, sizeof(sa.sun_path), "%s", argv[2]);
		unlink(argv[2]);
		lausch = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
		if (lausch < 0 || bind(lausch, (struct sockaddr *)&sa, sizeof(sa)) ||
		    listen(lausch, 4)) {
			perror("pdaf-dienst: Socket");
			return 1;
		}
		chmod(argv[2], 0660);
	}

	/*
	 * p[0] lauscht, p[1..n] sind die Verbindungen (nutzer[i - 1]). Die
	 * Nutzer liegen einzeln auf dem Heap: die PDAF-Instanz hält Zeiger auf
	 * ihre DCC-Karte, verschoben werden nur die Zeiger.
	 */
	struct nutzer *nutzer[MAX_NUTZER];
	struct pollfd p[1 + MAX_NUTZER];
	unsigned int n = 0;
	p[0].fd = lausch;
	p[0].events = POLLIN;

	for (;;) {
		/* Untätig ohne Verbindung: Ende, systemd startet bei Bedarf neu. */
		int r = poll(p, 1 + n, aktiviert && !n ? 60000 : -1);
		if (r == 0)
			return 0;
		if (r < 0) {
			if (errno == EINTR)
				continue;
			perror("pdaf-dienst: poll");
			return 1;
		}

		for (unsigned int i = 1; i <= n;) {
			if (p[i].revents && !bediene(nutzer[i - 1])) {
				close(p[i].fd);
				beende(nutzer[i - 1]);
				free(nutzer[i - 1]);
				p[i] = p[n];
				nutzer[i - 1] = nutzer[n - 1];
				n--;
				continue;
			}
			i++;
		}

		if (p[0].revents & POLLIN) {
			int fd = accept4(lausch, NULL, NULL, SOCK_CLOEXEC);
			if (fd < 0) {
				if (errno == EINTR || errno == EAGAIN)
					continue;
				perror("pdaf-dienst: accept");
				return 1;
			}
			struct nutzer *u = n < MAX_NUTZER ? calloc(1, sizeof(*u)) : NULL;
			if (!u) {
				fprintf(stderr, "pdaf-dienst: zu viele Verbindungen\n");
				close(fd);
				continue;
			}
			struct timeval tv = { .tv_sec = 1 };
			setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
			setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv));
			n++;
			p[n].fd = fd;
			p[n].events = POLLIN;
			p[n].revents = 0;
			u->fd = fd;
			nutzer[n - 1] = u;
		}
	}
}
