// SPDX-License-Identifier: GPL-2.0
/*
 * fp-bruecke – verbindet Androids Fingerabdruckdienst (AIDL
 * android.hardware.biometrics.fingerprint V3) mit Linux (Pixel 6, lokal).
 *
 * Läuft in der Android-Umgebung. Befehle zeilenweise auf stdin, Ereignisse
 * zeilenweise auf stdout:
 *
 *   sitzung <nutzer>          createSession (Sensor aus getSensorProps)
 *   schluessel                generateChallenge → ereignis schluessel <wert>
 *   schluessel-weg <wert>     revokeChallenge
 *   anlernen <hat-hex>        enroll mit der Freigabe des Gatekeepers (69 Byte)
 *   pruefen <wert>            authenticate
 *   abbrechen                 laufenden Auftrag beenden
 *   auflisten | entfernen <id…> | kennung | entsperren <hat-hex>
 *   unten <x> <y> <klein> <groß> | oben | hell
 *   ende                      Sitzung schließen
 *
 * Außerdem stellt sie die Dienste bereit, auf die Goodix' Dienst sich stützt:
 * Googles IDisplay (nur der helle Fleck unter dem Finger, Datei in $FP_LHBM)
 * sowie leer ISensorManager und IPower (ohne diesen wartet er 5 s).
 *
 * Bau: aarch64-linux-android30-clang -O2 -Wall -o fp-bruecke fp-bruecke.c -ldl
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

typedef struct AIBinder AIBinder;
typedef struct AIBinder_Class AIBinder_Class;
typedef struct AParcel AParcel;
typedef struct AStatus AStatus;
typedef struct AIBinder_DeathRecipient AIBinder_DeathRecipient;
typedef int32_t binder_status_t;
typedef uint32_t transaction_code_t;

#define FUNKTIONEN(F) \
	F(AIBinder_Class *, AIBinder_Class_define, (const char *, void *(*)(void *), void (*)(void *), \
		binder_status_t (*)(AIBinder *, transaction_code_t, const AParcel *, AParcel *))) \
	F(AIBinder *, AIBinder_new, (const AIBinder_Class *, void *)) \
	F(bool, AIBinder_associateClass, (AIBinder *, const AIBinder_Class *)) \
	F(void, AIBinder_markVintfStability, (AIBinder *)) \
	F(void, AIBinder_decStrong, (AIBinder *)) \
	F(binder_status_t, AIBinder_prepareTransaction, (AIBinder *, AParcel **)) \
	F(binder_status_t, AIBinder_transact, (AIBinder *, transaction_code_t, AParcel **, AParcel **, uint32_t)) \
	F(AIBinder_DeathRecipient *, AIBinder_DeathRecipient_new, (void (*)(void *))) \
	F(binder_status_t, AIBinder_linkToDeath, (AIBinder *, AIBinder_DeathRecipient *, void *)) \
	F(void, AParcel_delete, (AParcel *)) \
	F(int32_t, AParcel_getDataPosition, (const AParcel *)) \
	F(binder_status_t, AParcel_setDataPosition, (const AParcel *, int32_t)) \
	F(binder_status_t, AParcel_writeInt32, (AParcel *, int32_t)) \
	F(binder_status_t, AParcel_writeInt64, (AParcel *, int64_t)) \
	F(binder_status_t, AParcel_writeFloat, (AParcel *, float)) \
	F(binder_status_t, AParcel_writeBool, (AParcel *, bool)) \
	F(binder_status_t, AParcel_writeString, (AParcel *, const char *, int32_t)) \
	F(binder_status_t, AParcel_writeStrongBinder, (AParcel *, AIBinder *)) \
	F(binder_status_t, AParcel_writeInt32Array, (AParcel *, const int32_t *, int32_t)) \
	F(binder_status_t, AParcel_writeByteArray, (AParcel *, const int8_t *, int32_t)) \
	F(binder_status_t, AParcel_readInt32, (const AParcel *, int32_t *)) \
	F(binder_status_t, AParcel_readInt64, (const AParcel *, int64_t *)) \
	F(binder_status_t, AParcel_readByte, (const AParcel *, int8_t *)) \
	F(binder_status_t, AParcel_readBool, (const AParcel *, bool *)) \
	F(binder_status_t, AParcel_readStrongBinder, (const AParcel *, AIBinder **)) \
	F(binder_status_t, AParcel_readInt32Array, (const AParcel *, void *, \
		bool (*)(void *, int32_t, int32_t **))) \
	F(binder_status_t, AParcel_readStatusHeader, (const AParcel *, AStatus **)) \
	F(bool, AStatus_isOk, (const AStatus *)) \
	F(const char *, AStatus_getDescription, (const AStatus *)) \
	F(void, AStatus_delete, (AStatus *)) \
	F(AIBinder *, AServiceManager_waitForService, (const char *)) \
	F(int32_t, AServiceManager_addService, (AIBinder *, const char *)) \
	F(void, ABinderProcess_setThreadPoolMaxThreadCount, (uint32_t)) \
	F(void, ABinderProcess_startThreadPool, (void))

#define ANLEGEN(r, n, a) static r (*p_##n) a;
FUNKTIONEN(ANLEGEN)

#define CODE_VERSION	16777215
#define CODE_HASH	16777214

static pthread_mutex_t ausgabe = PTHREAD_MUTEX_INITIALIZER;
static const char *lhbm_datei;
static bool lhbm;
static AIBinder *dienst, *sitzung, *abbruch;
static const AIBinder_Class *k_abbruch;
static int32_t sensor;

static void melden(const char *f, ...)
{
	va_list a;

	pthread_mutex_lock(&ausgabe);
	va_start(a, f);
	vprintf(f, a);
	va_end(a);
	putchar('\n');
	fflush(stdout);
	pthread_mutex_unlock(&ausgabe);
}

static void *erzeugen(void *a) { return a; }
static void zerstoeren(void *d) { (void)d; }

/* Antwort ohne Fehler; danach folgen die Rückgabewerte */
static void gut(AParcel *aus) { p_AParcel_writeInt32(aus, 0); }

static void nicht_unterstuetzt(AParcel *aus)
{
	p_AParcel_writeInt32(aus, -7);	/* EX_UNSUPPORTED_OPERATION */
	p_AParcel_writeString(aus, NULL, -1);
	p_AParcel_writeInt32(aus, 0);
}

static bool feld(void *d, int32_t n, int32_t **p)
{
	int32_t **z = d;

	if (n < 0)
		return true;
	*z = calloc(n + 1, 4);	/* [0] = Anzahl */
	if (!*z)
		return false;
	**z = n;
	*p = *z + 1;
	return true;
}

/* ISessionCallback V3 */
static binder_status_t rueckruf(AIBinder *b, transaction_code_t c, const AParcel *ein, AParcel *aus)
{
	static const char *namen[] = { [10] = "gesperrt-aufgehoben", [11] = "beruehrung",
				       [12] = "liste", [13] = "entfernt" };
	int32_t i = 0, k = 0, *f = NULL;
	int64_t l = 0;
	int8_t y = 0;
	char z[1024];
	size_t n;

	(void)b;
	switch (c) {
	case 1:
		p_AParcel_readInt64(ein, &l);
		melden("ereignis schluessel %lld", (long long)l);
		break;
	case 2:
		melden("ereignis schluessel-weg");
		break;
	case 3:
	case 4:
		p_AParcel_readByte(ein, &y);
		p_AParcel_readInt32(ein, &i);
		melden("ereignis %s %d %d", c == 3 ? "aufnahme" : "fehler", y, i);
		break;
	case 5:
		p_AParcel_readInt32(ein, &i);
		p_AParcel_readInt32(ein, &k);
		melden("ereignis angelernt %d %d", i, k);
		break;
	case 6:
		p_AParcel_readInt32(ein, &i);
		melden("ereignis erkannt %d", i);
		break;
	case 7:
		melden("ereignis fremd");
		break;
	case 8:
		p_AParcel_readInt64(ein, &l);
		melden("ereignis gesperrt %lld", (long long)l);
		break;
	case 9:
		melden("ereignis gesperrt-dauerhaft");
		break;
	case 10:
	case 11:
		melden("ereignis %s", namen[c]);
		break;
	case 12:
	case 13:
		p_AParcel_readInt32Array(ein, &f, feld);
		n = snprintf(z, sizeof(z), "ereignis %s", namen[c]);
		for (i = 0; f && i < f[0] && n < sizeof(z) - 16; i++)
			n += snprintf(z + n, sizeof(z) - n, " %d", f[i + 1]);
		melden("%s", z);
		free(f);
		break;
	case 14:
		p_AParcel_readInt64(ein, &l);
		melden("ereignis kennung %lld", (long long)l);
		break;
	case 15:
		melden("ereignis kennung-ungueltig");
		break;
	case 16:
		melden("ereignis geschlossen");
		break;
	case CODE_VERSION:
		gut(aus);
		p_AParcel_writeInt32(aus, 3);
		return 0;
	case CODE_HASH:
		gut(aus);
		p_AParcel_writeString(aus, "", 0);
		return 0;
	default:
		melden("ereignis unbekannt %u", c);
		nicht_unterstuetzt(aus);
		return 0;
	}
	gut(aus);
	return 0;
}

static bool lhbm_setzen(bool an)
{
	int fd = lhbm_datei ? open(lhbm_datei, O_WRONLY | O_CLOEXEC) : -1;
	bool ok = fd >= 0 && write(fd, an ? "1" : "0", 1) == 1;

	if (!ok)
		melden("hinweis heller Fleck %d: %s", an, lhbm_datei ? strerror(errno) : "keine Datei");
	if (fd >= 0)
		close(fd);
	lhbm = ok && an;
	return ok;
}

/* Googles IDisplay V4: nur die Befehle für den hellen Fleck */
static binder_status_t anzeige(AIBinder *b, transaction_code_t c, const AParcel *ein, AParcel *aus)
{
	bool an = false;

	(void)b;
	switch (c) {
	case 8:			/* isLhbmSupported */
		gut(aus);
		p_AParcel_writeBool(aus, lhbm_datei);
		break;
	case 9:			/* setLhbmState */
		p_AParcel_readBool(ein, &an);
		if (!lhbm_setzen(an)) {
			nicht_unterstuetzt(aus);
			break;
		}
		gut(aus);
		melden("ereignis hell %d", an);
		break;
	case 10:		/* getLhbmState */
		gut(aus);
		p_AParcel_writeBool(aus, lhbm);
		break;
	case CODE_VERSION:
		gut(aus);
		p_AParcel_writeInt32(aus, 4);
		break;
	case CODE_HASH:
		gut(aus);
		p_AParcel_writeString(aus, "", 0);
		break;
	default:
		melden("hinweis IDisplay-Aufruf %u", c);
		nicht_unterstuetzt(aus);
	}
	return 0;
}

static binder_status_t leer(AIBinder *b, transaction_code_t c, const AParcel *ein, AParcel *aus)
{
	(void)b; (void)ein;
	if (c == CODE_VERSION) {
		gut(aus);
		p_AParcel_writeInt32(aus, 1);
	} else {
		nicht_unterstuetzt(aus);
	}
	return 0;
}

static void gestorben(void *c)
{
	(void)c;
	melden("ereignis dienst-weg");
	if (lhbm)
		lhbm_setzen(false);
	_exit(3);
}

static void anbieten(const char *name, const char *klasse,
		     binder_status_t (*f)(AIBinder *, transaction_code_t, const AParcel *, AParcel *))
{
	AIBinder *b = p_AIBinder_new(p_AIBinder_Class_define(klasse, erzeugen, zerstoeren, f), NULL);
	int32_t r;

	p_AIBinder_markVintfStability(b);
	r = p_AServiceManager_addService(b, name);
	if (r)
		melden("hinweis addService %s: %d", name, r);
}

/* Aufruf abschließen; *aus bleibt bei Erfolg zum Lesen der Rückgabe offen */
static bool senden(AIBinder *ziel, const char *was, transaction_code_t c, AParcel **ein, AParcel **aus)
{
	AParcel *r = NULL;
	AStatus *s = NULL;
	binder_status_t e = p_AIBinder_transact(ziel, c, ein, &r, 0);
	bool ok = !e && !p_AParcel_readStatusHeader(r, &s) && p_AStatus_isOk(s);

	if (!ok)
		melden("misslungen %s %d %s", was, e, s ? p_AStatus_getDescription(s) : "-");
	if (s)
		p_AStatus_delete(s);
	if (ok && aus)
		*aus = r;
	else if (r)
		p_AParcel_delete(r);
	if (ok && !aus)
		melden("ok %s", was);
	return ok;
}

static bool vorbereiten(AIBinder *ziel, const char *was, AParcel **p)
{
	if (!ziel) {
		melden("misslungen %s: keine Sitzung", was);
		return false;
	}
	return !p_AIBinder_prepareTransaction(ziel, p);
}

/* der Auftrag liefert einen ICancellationSignal zurück */
static void auftrag(const char *was, transaction_code_t c, AParcel **ein)
{
	AParcel *aus;

	if (!senden(sitzung, was, c, ein, &aus))
		return;
	if (abbruch)
		p_AIBinder_decStrong(abbruch);
	abbruch = NULL;
	p_AParcel_readStrongBinder(aus, &abbruch);
	if (abbruch)
		p_AIBinder_associateClass(abbruch, k_abbruch);
	p_AParcel_delete(aus);
	melden("ok %s", was);
}

/* Freigabe: hw_auth_token_t (69 Byte, gepackt) → HardwareAuthToken (AIDL) */
static bool hat_schreiben(AParcel *p, const char *hex)
{
	struct __attribute__((packed)) {
		uint8_t version;
		uint64_t challenge, nutzer, pruefer;
		uint32_t art;
		uint64_t zeit;
		int8_t mac[32];
	} t;
	int32_t a, e, az;
	size_t i;

	_Static_assert(sizeof(t) == 69, "hw_auth_token_t");
	for (i = 0; i < sizeof(t); i++)
		if (sscanf(hex + 2 * i, "%2hhx", (uint8_t *)&t + i) != 1)
			return false;
	p_AParcel_writeInt32(p, 1);
	a = p_AParcel_getDataPosition(p);
	p_AParcel_writeInt32(p, 0);
	p_AParcel_writeInt64(p, t.challenge);
	p_AParcel_writeInt64(p, t.nutzer);
	p_AParcel_writeInt64(p, t.pruefer);
	p_AParcel_writeInt32(p, __builtin_bswap32(t.art));
	p_AParcel_writeInt32(p, 1);	/* Timestamp */
	az = p_AParcel_getDataPosition(p);
	p_AParcel_writeInt32(p, 0);
	p_AParcel_writeInt64(p, __builtin_bswap64(t.zeit));
	e = p_AParcel_getDataPosition(p);
	p_AParcel_setDataPosition(p, az);
	p_AParcel_writeInt32(p, e - az);
	p_AParcel_setDataPosition(p, e);
	p_AParcel_writeByteArray(p, t.mac, sizeof(t.mac));
	e = p_AParcel_getDataPosition(p);
	p_AParcel_setDataPosition(p, a);
	p_AParcel_writeInt32(p, e - a);
	p_AParcel_setDataPosition(p, e);
	return true;
}

/* nur die Sensornummer wird gebraucht: SensorProps[] → CommonProps.sensorId */
static void sensor_lesen(void)
{
	AParcel *ein, *aus;
	int32_t n = 0, v[8] = { 0 };
	int i;

	if (!vorbereiten(dienst, "sensor", &ein) || !senden(dienst, "sensor", 1, &ein, &aus))
		return;
	p_AParcel_readInt32(aus, &n);
	for (i = 0; n > 0 && i < 8; i++)
		p_AParcel_readInt32(aus, &v[i]);
	/* [0] vorhanden, [1] Größe, [2] CommonProps vorhanden, [3] Größe, [4] sensorId, [5] Stärke, [6] maximale Anzahl */
	sensor = v[4];
	melden("sensor anzahl=%d id=%d staerke=%d hoechstens=%d", n, v[4], v[5], v[6]);
	p_AParcel_delete(aus);
}

static void befehl(char *z)
{
	const AIBinder_Class *k;
	char *was = strtok(z, " \n"), *a = strtok(NULL, "\n");
	AParcel *p, *aus = NULL;
	int32_t ids[32], n = 0;
	static const AIBinder_Class *k_rueckruf;
	static AIBinder *rr;

	if (!was)
		return;
	if (!strcmp(was, "sitzung")) {
		if (!k_rueckruf)
			k_rueckruf = p_AIBinder_Class_define(
				"android.hardware.biometrics.fingerprint.ISessionCallback",
				erzeugen, zerstoeren, rueckruf);
		if (!rr) {
			rr = p_AIBinder_new(k_rueckruf, NULL);
			p_AIBinder_markVintfStability(rr);
		}
		if (!vorbereiten(dienst, was, &p))
			return;
		p_AParcel_writeInt32(p, sensor);
		p_AParcel_writeInt32(p, a ? atoi(a) : 0);
		p_AParcel_writeStrongBinder(p, rr);
		if (!senden(dienst, was, 2, &p, &aus))
			return;
		p_AParcel_readStrongBinder(aus, &sitzung);
		p_AParcel_delete(aus);
		k = p_AIBinder_Class_define("android.hardware.biometrics.fingerprint.ISession",
					    erzeugen, zerstoeren, leer);
		if (sitzung && p_AIBinder_associateClass(sitzung, k))
			melden("ok sitzung");
		else
			melden("misslungen sitzung");
		return;
	}
	if (!strcmp(was, "abbrechen")) {
		/* ICancellationSignal.cancel ist oneway: keine Antwort, das Ende meldet onError(CANCELED) */
		if (vorbereiten(abbruch, was, &p)) {
			p_AIBinder_transact(abbruch, 1, &p, &aus, 1);
			if (aus)
				p_AParcel_delete(aus);
			melden("ok %s", was);
		}
		return;
	}
	if (!vorbereiten(sitzung, was, &p))
		return;
	if (!strcmp(was, "schluessel")) {
		senden(sitzung, was, 1, &p, NULL);
	} else if (!strcmp(was, "schluessel-weg") && a) {
		p_AParcel_writeInt64(p, strtoll(a, NULL, 0));
		senden(sitzung, was, 2, &p, NULL);
	} else if ((!strcmp(was, "anlernen") || !strcmp(was, "entsperren")) && a) {
		if (!hat_schreiben(p, a)) {
			p_AParcel_delete(p);
			melden("misslungen %s: Freigabe", was);
		} else if (*was == 'a') {
			auftrag(was, 3, &p);
		} else {
			senden(sitzung, was, 10, &p, NULL);
		}
	} else if (!strcmp(was, "pruefen")) {
		p_AParcel_writeInt64(p, a ? strtoll(a, NULL, 0) : 0);
		auftrag(was, 4, &p);
	} else if (!strcmp(was, "auflisten")) {
		senden(sitzung, was, 6, &p, NULL);
	} else if (!strcmp(was, "entfernen") && a) {
		for (a = strtok(a, " "); a && n < 32; a = strtok(NULL, " "))
			ids[n++] = atoi(a);
		p_AParcel_writeInt32Array(p, ids, n);
		senden(sitzung, was, 7, &p, NULL);
	} else if (!strcmp(was, "kennung")) {
		senden(sitzung, was, 8, &p, NULL);
	} else if ((!strcmp(was, "unten") && a) || !strcmp(was, "oben")) {
		/*
		 * Die Fassung mit PointerContext wie Androids SystemUI: Nur sie setzt den Merker „Finger liegt auf“,
		 * den der Dienst beim Prüfen abfragt. Mit onPointerDown endet jede Prüfung nach wenigen ms als
		 * „zu schnell abgehoben“ (Anlernen geht auch damit).
		 */
		bool unten = *was == 'u';
		struct timespec t;
		int x = 0, y = 0, anfang, ende;
		float k1 = 0, g = 0;

		if (unten)
			sscanf(a, "%d %d %f %f", &x, &y, &k1, &g);
		clock_gettime(CLOCK_MONOTONIC, &t);
		p_AParcel_writeInt32(p, 1);
		anfang = p_AParcel_getDataPosition(p);
		p_AParcel_writeInt32(p, 0);
		p_AParcel_writeInt32(p, 0);		/* pointerId */
		p_AParcel_writeFloat(p, x);
		p_AParcel_writeFloat(p, y);
		p_AParcel_writeFloat(p, k1);		/* minor */
		p_AParcel_writeFloat(p, g);		/* major */
		p_AParcel_writeFloat(p, 0);		/* orientation */
		p_AParcel_writeBool(p, false);		/* isAod */
		p_AParcel_writeInt64(p, t.tv_sec * 1000LL + t.tv_nsec / 1000000);	/* time */
		p_AParcel_writeInt64(p, t.tv_sec * 1000LL + t.tv_nsec / 1000000);	/* gestureStart */
		ende = p_AParcel_getDataPosition(p);
		p_AParcel_setDataPosition(p, anfang);
		p_AParcel_writeInt32(p, ende - anfang);
		p_AParcel_setDataPosition(p, ende);
		senden(sitzung, was, unten ? 18 : 19, &p, NULL);
	} else if (!strcmp(was, "hell")) {
		senden(sitzung, was, 14, &p, NULL);
	} else if (!strcmp(was, "ende")) {
		if (senden(sitzung, was, 11, &p, NULL))
			sitzung = NULL;
	} else {
		p_AParcel_delete(p);
		melden("misslungen %s: unbekannter Befehl", was);
	}
}

int main(void)
{
	void *h = dlopen("libbinder_ndk.so", RTLD_NOW);
	const AIBinder_Class *k;
	char z[4096];

	if (!h) {
		fprintf(stderr, "fp-bruecke: %s\n", dlerror());
		return 1;
	}
#define HOLEN(r, n, a) \
	if (!(*(void **)&p_##n = dlsym(h, #n))) { fprintf(stderr, "fp-bruecke: %s fehlt\n", #n); return 1; }
	FUNKTIONEN(HOLEN)

	lhbm_datei = getenv("FP_LHBM");
	p_ABinderProcess_setThreadPoolMaxThreadCount(2);
	p_ABinderProcess_startThreadPool();
	anbieten("com.google.hardware.pixel.display.IDisplay/default",
		 "com.google.hardware.pixel.display.IDisplay", anzeige);
	anbieten("android.frameworks.sensorservice.ISensorManager/default",
		 "android.frameworks.sensorservice.ISensorManager", leer);

	anbieten("android.hardware.power.IPower/default", "android.hardware.power.IPower", leer);

	melden("wartet");
	dienst = p_AServiceManager_waitForService("android.hardware.biometrics.fingerprint.IFingerprint/default");
	if (!dienst)
		return 2;
	k = p_AIBinder_Class_define("android.hardware.biometrics.fingerprint.IFingerprint",
				    erzeugen, zerstoeren, leer);
	if (!p_AIBinder_associateClass(dienst, k))
		return 2;
	k_abbruch = p_AIBinder_Class_define("android.hardware.biometrics.common.ICancellationSignal",
					    erzeugen, zerstoeren, leer);
	p_AIBinder_linkToDeath(dienst, p_AIBinder_DeathRecipient_new(gestorben), NULL);
	sensor_lesen();
	melden("bereit");

	while (fgets(z, sizeof(z), stdin))
		befehl(z);
	if (lhbm)
		lhbm_setzen(false);
	_exit(0);
}
