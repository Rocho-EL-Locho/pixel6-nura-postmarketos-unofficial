// SPDX-License-Identifier: GPL-2.0
/*
 * gnss-bridge – Pixel 6 (postmarketOS, lokal): lädt Broadcoms Android-GPS-HAL
 * (gps.default.so, legacy GpsInterface), startet die Ortung und reicht NMEA an
 * Linux weiter: auf stdout und an alle Clients eines Unix-Sockets (GeoClue
 * „nmea-socket“). Läuft als bionic-Programm in der Chroot /opt/android-gnss,
 * neben lhd und gpsd (Broadcom).
 *
 * Bau (Android-NDK): aarch64-linux-android30-clang -O2 -o gnss-bridge gnss-bridge.c
 * Aufruf:            gnss-bridge [socket-pfad] [intervall-ms] [breite länge genauigkeit-m]
 *                    (Näherungsposition für inject_location, z. B. aus WLAN-Ortung)
 * Umgebung:          GNSS_SUPL=aus → STANDALONE statt MS_BASED (keine SUPL-Assistenz)
 *
 * Strukturen nach AOSP hardware/libhardware (hardware.h, gps.h), nur das Nötige.
 */
#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

/* ---- AOSP hardware.h ---- */
struct hw_module_t;
struct hw_device_t;
struct hw_module_methods_t {
	int (*open)(const struct hw_module_t *module, const char *id,
		    struct hw_device_t **device);
};
struct hw_module_t {
	uint32_t tag;
	uint16_t module_api_version;
	uint16_t hal_api_version;
	const char *id;
	const char *name;
	const char *author;
	struct hw_module_methods_t *methods;
	void *dso;
	uint64_t reserved[32 - 7];
};
struct hw_device_t {
	uint32_t tag;
	uint32_t version;
	struct hw_module_t *module;
	uint64_t reserved[12];
	int (*close)(struct hw_device_t *device);
};

/* ---- AOSP gps.h / gnss-base.h ---- */
typedef int64_t GpsUtcTime;
typedef struct {
	size_t size;
	uint16_t flags;
	double latitude;
	double longitude;
	double altitude;
	float speed;
	float bearing;
	float accuracy;
	GpsUtcTime timestamp;
} GpsLocation;
typedef struct {
	size_t size;
	uint16_t status;
} GpsStatus;
typedef struct {
	size_t size;
	int num_svs;
	/* Rest unwichtig (nur gezählt) */
} GnssSvStatusHead;

typedef struct {
	size_t size;
	void (*location_cb)(GpsLocation *location);
	void (*status_cb)(GpsStatus *status);
	void (*sv_status_cb)(void *sv_info);
	void (*nmea_cb)(GpsUtcTime timestamp, const char *nmea, int length);
	void (*set_capabilities_cb)(uint32_t capabilities);
	void (*acquire_wakelock_cb)(void);
	void (*release_wakelock_cb)(void);
	pthread_t (*create_thread_cb)(const char *name, void (*start)(void *), void *arg);
	void (*request_utc_time_cb)(void);
	void (*set_system_info_cb)(const void *info);
	void (*gnss_sv_status_cb)(GnssSvStatusHead *sv_info);
} GpsCallbacks;

typedef struct {
	size_t size;
	int (*init)(GpsCallbacks *callbacks);
	int (*start)(void);
	int (*stop)(void);
	void (*cleanup)(void);
	int (*inject_time)(GpsUtcTime time, int64_t timeReference, int uncertainty);
	int (*inject_location)(double latitude, double longitude, float accuracy);
	void (*delete_aiding_data)(uint16_t flags);
	int (*set_position_mode)(uint32_t mode, uint32_t recurrence,
				 uint32_t min_interval, uint32_t preferred_accuracy,
				 uint32_t preferred_time);
	const void *(*get_extension)(const char *name);
} GpsInterface;

struct gps_device_t {
	struct hw_device_t common;
	const GpsInterface *(*get_gps_interface)(struct gps_device_t *dev);
};

#define GPS_POSITION_MODE_STANDALONE		0
#define GPS_POSITION_MODE_MS_BASED		1
#define GPS_POSITION_RECURRENCE_PERIODIC	0
#define GPS_LOCATION_HAS_LAT_LONG		0x0001
#define GPS_HAL_PATH "/vendor/lib64/hw/gps.default.so"

/* ---- NMEA-Verteiler ---- */
#define MAX_CLIENTS 8
static int clients[MAX_CLIENTS];
static pthread_mutex_t clients_lock = PTHREAD_MUTEX_INITIALIZER;
static volatile sig_atomic_t stop_requested;

static void broadcast(const char *buf, size_t len)
{
	pthread_mutex_lock(&clients_lock);
	for (int i = 0; i < MAX_CLIENTS; i++) {
		if (clients[i] <= 0)
			continue;
		if (send(clients[i], buf, len, MSG_NOSIGNAL | MSG_DONTWAIT) < 0 &&
		    errno != EAGAIN) {
			close(clients[i]);
			clients[i] = 0;
		}
	}
	pthread_mutex_unlock(&clients_lock);
}

static void *accept_thread(void *arg)
{
	int srv = *(int *)arg;

	for (;;) {
		int c = accept(srv, NULL, NULL);

		if (c < 0)
			continue;
		pthread_mutex_lock(&clients_lock);
		int placed = 0;
		for (int i = 0; i < MAX_CLIENTS && !placed; i++)
			if (clients[i] <= 0) {
				clients[i] = c;
				placed = 1;
			}
		pthread_mutex_unlock(&clients_lock);
		if (!placed)
			close(c);
		fprintf(stderr, "gnss-bridge: Client %s\n", placed ? "verbunden" : "abgewiesen");
	}
	return NULL;
}

static int start_socket(const char *path)
{
	static int srv;
	struct sockaddr_un sa = { .sun_family = AF_UNIX };
	pthread_t t;

	srv = socket(AF_UNIX, SOCK_STREAM, 0);
	if (srv < 0)
		return -1;
	unlink(path);
	strncpy(sa.sun_path, path, sizeof(sa.sun_path) - 1);
	if (bind(srv, (struct sockaddr *)&sa, sizeof(sa)) < 0 || listen(srv, 4) < 0)
		return -1;
	chmod(path, 0666);
	return pthread_create(&t, NULL, accept_thread, &srv);
}

/* ---- Rückrufe des HAL ---- */
static void cb_location(GpsLocation *l)
{
	if (l->flags & GPS_LOCATION_HAS_LAT_LONG)
		fprintf(stderr, "gnss-bridge: Position %.6f %.6f ±%.0f m Höhe %.0f m\n",
			l->latitude, l->longitude, l->accuracy, l->altitude);
}

static void cb_status(GpsStatus *s)
{
	fprintf(stderr, "gnss-bridge: Status %u\n", s->status);
}

static void cb_sv_status(void *sv) { (void)sv; }

static void cb_nmea(GpsUtcTime ts, const char *nmea, int len)
{
	(void)ts;
	if (len <= 0 || !nmea)
		return;
	fwrite(nmea, 1, len, stdout);
	if (nmea[len - 1] != '\n')
		fputc('\n', stdout);
	fflush(stdout);
	broadcast(nmea, len);
	if (nmea[len - 1] != '\n')
		broadcast("\r\n", 2);
}

static void cb_capabilities(uint32_t c)
{
	fprintf(stderr, "gnss-bridge: Fähigkeiten 0x%x\n", c);
}

static void cb_wakelock(void) { }

struct thread_arg {
	void (*fn)(void *);
	void *arg;
};

static void *thread_tramp(void *p)
{
	struct thread_arg ta = *(struct thread_arg *)p;

	free(p);
	ta.fn(ta.arg);
	return NULL;
}

static pthread_t cb_create_thread(const char *name, void (*fn)(void *), void *arg)
{
	pthread_t t = 0;
	struct thread_arg *ta = malloc(sizeof(*ta));

	if (!ta)
		return 0;
	ta->fn = fn;
	ta->arg = arg;
	if (pthread_create(&t, NULL, thread_tramp, ta)) {
		free(ta);
		return 0;
	}
	fprintf(stderr, "gnss-bridge: Thread %s\n", name ? name : "?");
	return t;
}

static void cb_request_utc(void) { }
static void cb_system_info(const void *i) { (void)i; }

static void cb_gnss_sv(GnssSvStatusHead *sv)
{
	static time_t last;
	time_t now = time(NULL);

	if (sv && now - last >= 10) {
		fprintf(stderr, "gnss-bridge: Satelliten sichtbar %d\n", sv->num_svs);
		last = now;
	}
}

static GpsCallbacks callbacks = {
	.size = sizeof(GpsCallbacks),
	.location_cb = cb_location,
	.status_cb = cb_status,
	.sv_status_cb = cb_sv_status,
	.nmea_cb = cb_nmea,
	.set_capabilities_cb = cb_capabilities,
	.acquire_wakelock_cb = cb_wakelock,
	.release_wakelock_cb = cb_wakelock,
	.create_thread_cb = cb_create_thread,
	.request_utc_time_cb = cb_request_utc,
	.set_system_info_cb = cb_system_info,
	.gnss_sv_status_cb = cb_gnss_sv,
};

/* ---- SUPL: AGPS / AGPS-RIL (AOSP gps.h, Broadcom-Abweichungen siehe unten) ----
 * Bei STANDALONE schaltet gpsd SUPL selbst ab; mit MS_BASED holt es Assistenzdaten
 * über den Dienst scd. Nötig sind Server, Netzstatus und eine Antwort auf die
 * SetID-Anfrage (ohne SIM: Typ NONE). Spike: docs/gps/2026-10-16-supl-spike.md */
#define AGPS_TYPE_SUPL			1
#define AGPS_SETID_TYPE_NONE		0
#define AGPS_RIL_NETWORK_TYPE_WIFI	1

typedef struct {
	size_t size;
	uint16_t type;
	uint16_t status;
	uint32_t ipaddr;
	struct sockaddr_storage addr;
} AGpsStatus;
/* Broadcoms gps.default.so ruft das zweite Feld (AOSP: create_thread_cb) mit
 * Log-Argumenten ("%s(%d, …)") auf – ein Thread-Erzeuger dort stürzt ab */
typedef struct {
	void (*status_cb)(AGpsStatus *status);
	uintptr_t (*platz2)(uintptr_t, uintptr_t, uintptr_t);
} AGpsCallbacks;
typedef struct {
	size_t size;
	void (*init)(AGpsCallbacks *callbacks);
	int (*data_conn_open)(const char *apn);
	int (*data_conn_closed)(void);
	int (*data_conn_failed)(void);
	int (*set_server)(uint16_t type, const char *hostname, int port);
} AGpsInterface;
/* ebenso das dritte Feld (AOSP: create_thread_cb), Aufruf mit (1, NULL, NULL) */
typedef struct {
	void (*request_setid)(uint32_t flags);
	void (*request_refloc)(uint32_t flags);
	uintptr_t (*platz3)(uintptr_t, uintptr_t, uintptr_t);
} AGpsRilCallbacks;
typedef struct {
	size_t size;
	void (*init)(AGpsRilCallbacks *callbacks);
	void (*set_ref_location)(const void *ref, size_t sz);
	void (*set_set_id)(uint16_t type, const char *setid);
	void (*ni_message)(uint8_t *msg, size_t len);
	void (*update_network_state)(int connected, int type, int roaming, const char *extra);
	void (*update_network_availability)(int available, const char *apn);
} AGpsRilInterface;

static const AGpsRilInterface *agps_ril;

static void cb_agps_status(AGpsStatus *st)
{
	fprintf(stderr, "gnss-bridge: AGPS-Status Typ %u Status %u\n", st->type, st->status);
}

static uintptr_t cb_platzhalter(uintptr_t a, uintptr_t b, uintptr_t c)
{
	(void)a; (void)b; (void)c;
	return 0;
}

/* set_set_id nicht im Rückruf-Thread der HAL aufrufen (sonst keine SetID/Absturz) */
static void *setid_thread(void *p)
{
	(void)p;
	agps_ril->set_set_id(AGPS_SETID_TYPE_NONE, "");
	return NULL;
}

static void cb_ril_setid(uint32_t flags)
{
	pthread_t t;

	(void)flags;
	/* kommt auch ohne eingerichtete AGPS-RIL-Erweiterung (GNSS_SUPL=aus) */
	if (agps_ril && !pthread_create(&t, NULL, setid_thread, NULL))
		pthread_detach(t);
}

static void cb_ril_refloc(uint32_t flags) { (void)flags; }

static AGpsCallbacks agps_callbacks = {
	.status_cb = cb_agps_status,
	.platz2 = cb_platzhalter,
};
static AGpsRilCallbacks agps_ril_callbacks = {
	.request_setid = cb_ril_setid,
	.request_refloc = cb_ril_refloc,
	.platz3 = cb_platzhalter,
};

static int supl_einrichten(const GpsInterface *gps)
{
	const AGpsInterface *agps = gps->get_extension("agps");

	agps_ril = gps->get_extension("agps_ril");
	if (!agps || !agps_ril) {
		fprintf(stderr, "gnss-bridge: AGPS-Erweiterungen fehlen, ohne SUPL\n");
		return -1;
	}
	agps->init(&agps_callbacks);
	agps->set_server(AGPS_TYPE_SUPL, "supl.google.com", 7275);
	agps_ril->init(&agps_ril_callbacks);
	agps_ril->update_network_state(1, AGPS_RIL_NETWORK_TYPE_WIFI, 0, NULL);
	agps_ril->update_network_availability(1, "internet");
	return 0;
}

static void on_signal(int sig)
{
	(void)sig;
	stop_requested = 1;
}

int main(int argc, char **argv)
{
	const char *sock = argc > 1 ? argv[1] : NULL;
	uint32_t interval = argc > 2 ? (uint32_t)atoi(argv[2]) : 1000;
	struct hw_module_t *mod;
	struct hw_device_t *dev = NULL;
	const GpsInterface *gps;
	uint32_t modus;
	void *h;

	signal(SIGTERM, on_signal);
	signal(SIGINT, on_signal);

	h = dlopen(GPS_HAL_PATH, RTLD_NOW);
	if (!h) {
		fprintf(stderr, "gnss-bridge: dlopen: %s\n", dlerror());
		return 1;
	}
	mod = dlsym(h, "HMI");
	if (!mod || !mod->methods || !mod->methods->open) {
		fprintf(stderr, "gnss-bridge: HMI fehlt\n");
		return 1;
	}
	fprintf(stderr, "gnss-bridge: Modul %s (%s, %s) API %u.%u\n", mod->id, mod->name,
		mod->author, mod->module_api_version, mod->hal_api_version);
	if (mod->methods->open(mod, "gps", &dev) || !dev) {
		fprintf(stderr, "gnss-bridge: open fehlgeschlagen\n");
		return 1;
	}
	gps = ((struct gps_device_t *)dev)->get_gps_interface((struct gps_device_t *)dev);
	if (!gps) {
		fprintf(stderr, "gnss-bridge: keine GpsInterface\n");
		return 1;
	}
	fprintf(stderr, "gnss-bridge: GpsInterface Größe %zu\n", gps->size);

	if (sock && start_socket(sock))
		fprintf(stderr, "gnss-bridge: Socket %s: %s\n", sock, strerror(errno));

	if (gps->init(&callbacks)) {
		fprintf(stderr, "gnss-bridge: init fehlgeschlagen\n");
		return 1;
	}
	{
		/* Zeit einspeisen (Systemuhr per NTP/RTC); bei Android liefert sie
		 * das Modem – ohne startet die Engine mit unbekannter Zeit */
		struct timespec rt, bt;

		clock_gettime(CLOCK_REALTIME, &rt);
		clock_gettime(CLOCK_BOOTTIME, &bt);
		if (gps->inject_time && gps->inject_time((int64_t)rt.tv_sec * 1000 + rt.tv_nsec / 1000000,
				     (int64_t)bt.tv_sec * 1000 + bt.tv_nsec / 1000000, 500))
			fprintf(stderr, "gnss-bridge: inject_time fehlgeschlagen\n");
	}
	if (argc > 5) {
		/* Näherungsposition: ohne sie startet die Engine mit Pos[F] und kann
		 * Höhe/Azimut der Satelliten trotz LTO nicht vorhersagen */
		double lat = atof(argv[3]), lon = atof(argv[4]);
		float acc = (float)atof(argv[5]);

		if (!gps->inject_location || gps->inject_location(lat, lon, acc))
			fprintf(stderr, "gnss-bridge: inject_location fehlgeschlagen\n");
		else
			fprintf(stderr, "gnss-bridge: Position %.4f %.4f ±%.0f m eingespeist\n",
				lat, lon, acc);
	}
	{
		const char *supl = getenv("GNSS_SUPL");

		modus = GPS_POSITION_MODE_STANDALONE;
		if (!(supl && !strcmp(supl, "aus")) && !supl_einrichten(gps))
			modus = GPS_POSITION_MODE_MS_BASED;
		fprintf(stderr, "gnss-bridge: %s\n", modus == GPS_POSITION_MODE_MS_BASED ?
			"SUPL an (MS_BASED)" : "ohne SUPL (STANDALONE)");
	}
	if (gps->set_position_mode(modus,
				   GPS_POSITION_RECURRENCE_PERIODIC, interval, 0, 0))
		fprintf(stderr, "gnss-bridge: set_position_mode fehlgeschlagen\n");
	if (gps->start()) {
		fprintf(stderr, "gnss-bridge: start fehlgeschlagen\n");
		return 1;
	}
	fprintf(stderr, "gnss-bridge: Ortung gestartet (Intervall %u ms)\n", interval);

	while (!stop_requested)
		pause();

	gps->stop();
	gps->cleanup();
	fprintf(stderr, "gnss-bridge: beendet\n");
	return 0;
}
