/*
 * gcam-AE-Dienst: führt Googles libgcam_ae.so (Pixel-6-Kamera-HAL) für libcamera
 * aus. Bionic-Programm (NDK), Protokoll in gcam-ae-protokoll.h.
 * Lokal für das Pixel 6 (Kamera K.5c), nicht für upstream.
 *
 *   gcam-ae-dienst <libgcam_ae.so> [socket-pfad]
 *
 * Mit systemd-Socket-Aktivierung (LISTEN_FDS=1) kommt der lauschende Socket als
 * fd 3, der Dienst endet nach 60 s ohne Verbindung. Ohne Aktivierung bindet er
 * an den Pfad (zum Testen) und läuft weiter.
 *
 * Bis zu MAX_NUTZER Verbindungen gleichzeitig (jede libcamera-IPA hält ihre
 * Verbindung, z. B. die von WirePlumber dauerhaft); jede lesbare Verbindung
 * bekommt eine Anfrage beantwortet. Lese-/Schreibgrenze je Verbindung 1 s.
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

#include "gcam-ae-protokoll.h"

struct SensorInfo {			/* 0x28 */
	const char *make;
	const char *device;
	int32_t sensor_id;
	float max_analog_gain;
	float frame_readout_time_ms;
	float min_iso;
	float f_number;
	uint8_t rest[0x28 - 0x24];
};

struct HalAeStats {			/* 0x90 */
	int32_t white_level_for_stats;
	uint32_t h_num;
	uint32_t v_num;
	uint32_t pad;
	uint32_t *sum_r, *sum_gr, *sum_gb, *sum_b;
	uint16_t *cnt_r, *cnt_gr, *cnt_gb, *cnt_b;
	uint32_t *sat_sum_r, *sat_sum_b, *sat_sum_gr, *sat_sum_gb;	/* R, B, Gr, Gb */
	uint16_t *sat_cnt_r, *sat_cnt_gr, *sat_cnt_gb, *sat_cnt_b;
};

struct ProcessAeStatsOutput {		/* 0x38 */
	float final_short_tet, final_long_tet, final_portrait_tet;
	float ideal_short_tet, ideal_long_tet, ideal_portrait_tet;
	float predicted_image_brightness, log_scene_brightness;
	float pure_fraction_of_pixels, weighted_fraction_of_pixels;
	float motion_magnitude_pix, metering_interval_ms, filtered_motion_speed_pix_per_ms;
	float safe_underexposure;
};

typedef int (*process_ae_stats_t)(const struct SensorInfo *si, float viewfinder_display_tet,
				  float max_underexposure, float max_hdr_ratio_override,
				  float manual_short_tet, float manual_long_tet,
				  float manual_portrait_tet, float night_factor,
				  float exposure_time_ms, float gain_applied_so_far,
				  long timestamp_ns, const float *wb_gains_rggb, const float *rgb2rgb,
				  const void *rects, int rect_count, const void *faces, int face_count,
				  int ux_mode, int log_level, const struct HalAeStats *stats,
				  bool motion_metering_enable, const void *mm_cfg, const void *mm_data,
				  const void *seg, struct ProcessAeStatsOutput *out);

typedef int (*run_factorize_tet_t)(const struct SensorInfo *si, int ux_mode, int log_level,
				   float short_tet, float long_tet, float min_exposure_time_ms,
				   float max_exposure_time_ms, bool use_motion_tet_model,
				   bool time_from_long_tet, float night_factor, const void *overrides,
				   float *out_exposure_time_ms, float *out_overall_gain);

static process_ae_stats_t process;
static run_factorize_tet_t factorize;

#define MAX_NUTZER 8

/* Rasterdaten der größten erlaubten Anfrage */
static uint8_t daten[GCAM_AE_MAX_ZONEN * 48];

static double jetzt_ms(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return ts.tv_sec * 1e3 + ts.tv_nsec / 1e6;
}

static bool lies_alles(int fd, void *puffer, size_t n)
{
	uint8_t *p = puffer;
	while (n) {
		ssize_t r = read(fd, p, n);
		if (r < 0 && errno == EINTR)
			continue;
		if (r <= 0)
			return false;
		p += r;
		n -= r;
	}
	return true;
}

static bool schreib_alles(int fd, const void *puffer, size_t n)
{
	const uint8_t *p = puffer;
	while (n) {
		ssize_t r = write(fd, p, n);
		if (r < 0 && errno == EINTR)
			continue;
		if (r <= 0)
			return false;
		p += r;
		n -= r;
	}
	return true;
}

static void sensor_info(const struct gcam_ae_anfrage *a, struct SensorInfo *si)
{
	memset(si, 0, sizeof(*si));
	si->make = "Google";
	si->device = "oriole";
	si->sensor_id = a->sensor_id;
	si->max_analog_gain = a->max_analog_gain;
	si->frame_readout_time_ms = a->frame_readout_time_ms;
	si->min_iso = a->min_iso;
	si->f_number = a->f_number;
}

static void zerlege(const struct gcam_ae_anfrage *a, struct gcam_ae_antwort *w)
{
	struct SensorInfo si;
	sensor_info(a, &si);
	memset(w, 0, sizeof(*w));
	w->magie = GCAM_AE_MAGIE;
	double t0 = jetzt_ms();
	w->rc_factorize = factorize(&si, a->ux_mode, 0, a->zerlege_tet, a->zerlege_tet,
				    a->min_exposure_time_ms, a->max_exposure_time_ms, false, false,
				    a->night_factor, NULL, &w->exposure_time_ms, &w->overall_gain);
	w->dauer_ms = jetzt_ms() - t0;
}

static void beantworte(const struct gcam_ae_anfrage *a, struct gcam_ae_antwort *w)
{
	const size_t z = a->zonen_h * a->zonen_v;
	uint32_t *sum = (uint32_t *)daten;
	uint16_t *cnt = (uint16_t *)(sum + 4 * z);
	uint32_t *sat_sum = (uint32_t *)(cnt + 4 * z);
	uint16_t *sat_cnt = (uint16_t *)(sat_sum + 4 * z);

	struct SensorInfo si;
	sensor_info(a, &si);

	struct HalAeStats st;
	memset(&st, 0, sizeof(st));
	st.white_level_for_stats = a->white_level;
	st.h_num = a->zonen_h;
	st.v_num = a->zonen_v;
	st.sum_r = sum; st.sum_gr = sum + z; st.sum_gb = sum + 2 * z; st.sum_b = sum + 3 * z;
	st.cnt_r = cnt; st.cnt_gr = cnt + z; st.cnt_gb = cnt + 2 * z; st.cnt_b = cnt + 3 * z;
	st.sat_sum_r = sat_sum; st.sat_sum_gr = sat_sum + z;
	st.sat_sum_gb = sat_sum + 2 * z; st.sat_sum_b = sat_sum + 3 * z;
	st.sat_cnt_r = sat_cnt; st.sat_cnt_gr = sat_cnt + z;
	st.sat_cnt_gb = sat_cnt + 2 * z; st.sat_cnt_b = sat_cnt + 3 * z;

	struct ProcessAeStatsOutput out;
	memset(&out, 0, sizeof(out));
	memset(w, 0, sizeof(*w));
	w->magie = GCAM_AE_MAGIE;

	double t0 = jetzt_ms();
	w->rc_process = process(&si, a->viewfinder_display_tet, a->max_underexposure, 0.0f,
				0.0f, 0.0f, 0.0f, a->night_factor, a->exposure_time_ms,
				a->gain_applied_so_far, a->timestamp_ns, a->wb_rggb, a->rgb2rgb,
				NULL, 0, NULL, 0, a->ux_mode, 0, &st, false, NULL, NULL, NULL, &out);
	w->final_short_tet = out.final_short_tet;
	w->final_long_tet = out.final_long_tet;
	w->final_portrait_tet = out.final_portrait_tet;
	w->ideal_short_tet = out.ideal_short_tet;
	w->ideal_long_tet = out.ideal_long_tet;
	w->ideal_portrait_tet = out.ideal_portrait_tet;
	w->predicted_image_brightness = out.predicted_image_brightness;
	w->log_scene_brightness = out.log_scene_brightness;
	w->safe_underexposure = out.safe_underexposure;

	if (w->rc_process == 0)
		w->rc_factorize = factorize(&si, a->ux_mode, 0, out.final_short_tet,
					    out.final_long_tet, a->min_exposure_time_ms,
					    a->max_exposure_time_ms, false, false, a->night_factor,
					    NULL, &w->exposure_time_ms, &w->overall_gain);
	else
		w->rc_factorize = -1;
	w->dauer_ms = jetzt_ms() - t0;
}

/* Eine Anfrage lesen und beantworten; false: Verbindung schließen. */
static bool bediene(int fd)
{
	struct gcam_ae_anfrage a;
	struct gcam_ae_antwort w;

	if (!lies_alles(fd, &a, sizeof(a)))
		return false;
	if (a.magie != GCAM_AE_MAGIE) {
		fprintf(stderr, "gcam-ae-dienst: ungültige Anfrage\n");
		return false;
	}
	if (a.art == GCAM_AE_ZERLEGEN) {
		zerlege(&a, &w);
	} else if (a.art == GCAM_AE_VOLL && a.zonen_h && a.zonen_v &&
		   a.zonen_h * a.zonen_v <= GCAM_AE_MAX_ZONEN) {
		if (!lies_alles(fd, daten, (size_t)a.zonen_h * a.zonen_v * 48))
			return false;
		beantworte(&a, &w);
	} else {
		fprintf(stderr, "gcam-ae-dienst: ungültige Anfrage\n");
		return false;
	}
	return schreib_alles(fd, &w, sizeof(w));
}

int main(int argc, char **argv)
{
	if (argc < 2) {
		fprintf(stderr, "Aufruf: %s <libgcam_ae.so> [socket-pfad]\n", argv[0]);
		return 2;
	}

	void *h = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
	if (!h) {
		fprintf(stderr, "gcam-ae-dienst: %s\n", dlerror());
		return 1;
	}
	process = (process_ae_stats_t)dlsym(h,
		"_ZN4gcam2ae6driver14ProcessAeStatsERKNS1_10SensorInfoEffffffffflPKfS6_PKNS1_25HalWeightedNormalizedRectEiPKNS1_11HalFaceInfoEiNS1_9HalUxModeEiPKNS1_10HalAeStatsEbPKNS1_31MotionMeteringStatsConfigResultEPKNS1_23MotionMeteringStatsDataEPKNS1_16SegmentationMaskEPNS1_20ProcessAeStatsOutputE");
	factorize = (run_factorize_tet_t)dlsym(h,
		"_ZN4gcam2ae6driver15RunFactorizeTetERKNS1_10SensorInfoENS1_9HalUxModeEiffffbbfPKNS1_30ExposureFactorizationOverridesEPfS9_");
	if (!process || !factorize) {
		fprintf(stderr, "gcam-ae-dienst: Funktionen fehlen\n");
		return 1;
	}

	int lausch;
	bool aktiviert = getenv("LISTEN_FDS") && atoi(getenv("LISTEN_FDS")) == 1;
	if (aktiviert) {
		lausch = 3;
	} else {
		if (argc < 3) {
			fprintf(stderr, "gcam-ae-dienst: ohne Socket-Aktivierung Pfad angeben\n");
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
			perror("gcam-ae-dienst: Socket");
			return 1;
		}
		chmod(argv[2], 0660);
	}

	/* p[0] lauscht, p[1..n] sind die Verbindungen. */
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
			perror("gcam-ae-dienst: poll");
			return 1;
		}

		for (unsigned int i = 1; i <= n;) {
			if (p[i].revents && !bediene(p[i].fd)) {
				close(p[i].fd);
				p[i] = p[n--];
				continue;
			}
			i++;
		}

		if (p[0].revents & POLLIN) {
			int fd = accept4(lausch, NULL, NULL, SOCK_CLOEXEC);
			if (fd < 0) {
				if (errno == EINTR || errno == EAGAIN)
					continue;
				perror("gcam-ae-dienst: accept");
				return 1;
			}
			if (n == MAX_NUTZER) {
				fprintf(stderr, "gcam-ae-dienst: zu viele Verbindungen\n");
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
		}
	}
}
