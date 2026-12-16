// SPDX-License-Identifier: GPL-2.0
/*
 * libprop.so – Androids Property-Dienst im Kleinen, per LD_PRELOAD für cbd, rfsd
 * und später libsitril (Telefonie M.2). Ohne init gibt es keinen
 * property_service; die Modemprogramme verständigen sich aber darüber:
 * cbd nennt rfsd den Pfad der Firmware (vendor.modem.bin.path), rfsd meldet
 * „NV geprüft“ (vendor.ril.cbd.rfs_check_done). Fehlt das, LÖSCHT rfsd die EFS-
 * Dateien („Going to clear EFS for FDR case“).
 *
 * Je Property eine Datei unter /data/props, atomar ersetzt. Überdeckt die
 * property_*-Funktionen aus libcutils und __system_property_get/_set/_read aus
 * libc. Meldet jedes Setzen auf stderr.
 *
 * Bau: s. bau.sh (ohne NDK, gegen einen leeren libc-Stumpf).
 */
typedef unsigned long size_t;
typedef long ssize_t;
#define PROP_MAX 92
#define O_RDONLY 0
#define O_WRONLY 1
#define O_CREAT 0100
#define O_TRUNC 01000
#define O_CLOEXEC 02000000

int open(const char *, int, ...);
ssize_t read(int, void *, size_t);
ssize_t write(int, const void *, size_t);
int close(int);
int rename(const char *, const char *);
int getpid(void);

static size_t laenge(const char *s)
{
	size_t n = 0;

	while (s[n])
		n++;
	return n;
}

static char *anfuegen(char *z, const char *s, const char *ende)
{
	while (*s && z < ende - 1)
		*z++ = *s++;
	*z = 0;
	return z;
}

static int pfad(char *b, size_t n, const char *key, const char *anhang)
{
	char *z = anfuegen(b, "/data/props/", b + n);
	const char *k;

	for (k = key; *k; k++)	/* kein „/“, kein führender Punkt */
		if (*k == '/' || (k == key && *k == '.'))
			return -1;
	z = anfuegen(z, key, b + n);
	anfuegen(z, anhang, b + n);
	return 0;
}

static int lies(const char *key, char *wert)
{
	char p[256];
	ssize_t n;
	int fd;

	if (!key || pfad(p, sizeof(p), key, ""))
		return -1;
	fd = open(p, O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	n = read(fd, wert, PROP_MAX - 1);
	close(fd);
	if (n < 0)
		return -1;
	while (n > 0 && wert[n - 1] == '\n')
		n--;
	wert[n] = 0;
	return n;
}

int property_set(const char *key, const char *wert)
{
	char p[256], t[256], m[512], nr[16];
	unsigned int pid = getpid();
	char *z;
	int fd, i = sizeof(nr) - 1;

	if (!wert)
		wert = "";
	nr[i] = 0;
	do
		nr[--i] = '0' + pid % 10;
	while (pid /= 10);
	nr[--i] = '.';
	if (!key || pfad(p, sizeof(p), key, "") || pfad(t, sizeof(t), key, nr + i))
		return -1;
	fd = open(t, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
	if (fd < 0)
		return -1;
	write(fd, wert, laenge(wert));
	close(fd);
	if (rename(t, p))
		return -1;
	z = anfuegen(m, "prop ", m + sizeof(m));
	z = anfuegen(z, key, m + sizeof(m));
	z = anfuegen(z, " = ", m + sizeof(m));
	z = anfuegen(z, wert, m + sizeof(m) - 1);
	z = anfuegen(z, "\n", m + sizeof(m));
	write(2, m, z - m);
	return 0;
}

int property_get(const char *key, char *wert, const char *vorgabe)
{
	int n = lies(key, wert);

	if (n > 0)
		return n;
	anfuegen(wert, vorgabe ? vorgabe : "", wert + PROP_MAX);
	return laenge(wert);
}

static int gleich(const char *a, const char *b)
{
	while (*a && *a == *b)
		a++, b++;
	return *a == *b;
}

signed char property_get_bool(const char *key, signed char vorgabe)
{
	char w[PROP_MAX];

	if (lies(key, w) <= 0)
		return vorgabe;
	if (gleich(w, "1") || gleich(w, "y") || gleich(w, "yes") || gleich(w, "on") || gleich(w, "true"))
		return 1;
	if (gleich(w, "0") || gleich(w, "n") || gleich(w, "no") || gleich(w, "off") || gleich(w, "false"))
		return 0;
	return vorgabe;
}

long property_get_int64(const char *key, long vorgabe)
{
	char w[PROP_MAX], *p = w;
	int minus = 0;
	long v = 0;

	if (lies(key, w) <= 0)
		return vorgabe;
	if (*p == '-')
		minus = 1, p++;
	if (!*p)
		return vorgabe;
	for (; *p; p++) {
		if (*p < '0' || *p > '9')
			return vorgabe;
		v = v * 10 + *p - '0';
	}
	return minus ? -v : v;
}

int property_get_int32(const char *key, int vorgabe)
{
	return property_get_int64(key, vorgabe);
}

int __system_property_get(const char *key, char *wert)
{
	int n = lies(key, wert);

	if (n < 0)
		*wert = 0, n = 0;
	return n;
}

int __system_property_set(const char *key, const char *wert)
{
	return property_set(key, wert);
}
