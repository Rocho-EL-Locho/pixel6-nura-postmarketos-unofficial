// SPDX-License-Identifier: GPL-2.0
/*
 * libgnss-shim.so – Pixel 6 (postmarketOS, lokal), per LD_PRELOAD in Broadcoms gpsd.
 * (Androids Sensor-Dienst ersetzt fake-sensorservice; ein NULL von
 * AServiceManager_waitForService führte in gpsd zu einer Endlosschleife.)
 */
/*
 * Samsung-Modem-RIL (libsitril-gps.so): unter postmarketOS kein rild → GpsOpen()
 * scheitert und gpsd bricht ab („Failed to start RIL client“, SIGABRT). Ohne Modem
 * genügt ein „verbunden, aber stumm“: alle vier von gpsd genutzten Aufrufe melden
 * Erfolg; Assistenzdaten vom Netz kommen dann nie.
 */
int GpsOpen(void) { return 0; }
int GpsClose(void) { return 0; }
int RegisterCallback(void *a, void *b) { (void)a; (void)b; return 0; }
int RequestAGPS(void *a, int b) { (void)a; (void)b; return 0; }
