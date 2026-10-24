/*
 * Prüft, ob Googles libgcam_ae.so (Pixel-6-Kamera-HAL) in der Bionic-Umgebung
 * lädt und die exportierten AE-Funktionen findet. Ruft nichts auf.
 * Lokal für das Pixel 6 (Kamera K.5b), nicht für upstream.
 *
 *   gcam-ae-probe [pfad/zu/libgcam_ae.so]
 */
#include <dlfcn.h>
#include <stdio.h>

static const char *const symbole[] = {
	"_ZN4gcam2ae6driver14ProcessAeStatsERKNS1_10SensorInfoEffffffffflPKfS6_PKNS1_25HalWeightedNormalizedRectEiPKNS1_11HalFaceInfoEiNS1_9HalUxModeEiPKNS1_10HalAeStatsEbPKNS1_31MotionMeteringStatsConfigResultEPKNS1_23MotionMeteringStatsDataEPKNS1_16SegmentationMaskEPNS1_20ProcessAeStatsOutputE",
	"_ZN4gcam2ae6driver15RunFactorizeTetERKNS1_10SensorInfoENS1_9HalUxModeEiffffbbfPKNS1_30ExposureFactorizationOverridesEPfS9_",
	"_ZN4gcam2ae6driver28GetMotionMeteringStatsConfigEPKNS1_16RegionOfInterestEiPNS1_32MotionMeteringStatsConfigRequestE",
	"_ZN4gcam2ae6driver14EstimateMotionERKNS1_10SensorInfoEffliPKNS1_10HalAeStatsEPKNS1_31MotionMeteringStatsConfigResultEPKNS1_23MotionMeteringStatsDataEPNS1_22MotionEstimationOutputE",
};

int main(int argc, char **argv)
{
	const char *pfad = argc > 1 ? argv[1] : "libgcam_ae.so";
	void *h = dlopen(pfad, RTLD_NOW | RTLD_LOCAL);
	if (!h) {
		printf("dlopen %s: %s\n", pfad, dlerror());
		return 1;
	}
	int fehlt = 0;
	for (unsigned int i = 0; i < sizeof(symbole) / sizeof(symbole[0]); i++) {
		void *p = dlsym(h, symbole[i]);
		printf("%-14s %p\n", p ? "gefunden" : "FEHLT", p);
		fehlt += !p;
	}
	return fehlt ? 2 : 0;
}
