// SPDX-License-Identifier: GPL-2.0
/*
 * libfpprop.so – Androids Einstellungen (Properties) für die Fingerabdruck-
 * Umgebung, per LD_PRELOAD: je Einstellung eine Datei unter /data/props.
 * Ergänzt die Aufrufe, die libprop.so (Modem) nicht kennt: libbase liest über
 * __system_property_find und __system_property_read_callback.
 */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct prop_info {
	char name[128];
};

static int lesen(const char *name, char *wert, size_t n)
{
	char p[192];
	ssize_t l;
	int fd;

	if (strchr(name, '/') || *name == '.')
		return -1;
	snprintf(p, sizeof(p), "/data/props/%s", name);
	fd = open(p, O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	l = read(fd, wert, n - 1);
	close(fd);
	if (l < 0)
		return -1;
	wert[l] = 0;
	return l;
}

const struct prop_info *__system_property_find(const char *name)
{
	struct prop_info *p;
	char w[92];

	if (lesen(name, w, sizeof(w)) < 0)
		return NULL;
	/* bleibt wie bei Android gültig bis zum Prozessende; gesucht wird nur beim Start */
	p = calloc(1, sizeof(*p));
	if (p)
		strncpy(p->name, name, sizeof(p->name) - 1);
	return p;
}

void __system_property_read_callback(const struct prop_info *p,
				     void (*f)(void *, const char *, const char *, uint32_t), void *d)
{
	char w[92] = "";

	lesen(p->name, w, sizeof(w));
	f(d, p->name, w, 1);
}

int __system_property_get(const char *name, char *wert)
{
	int l = lesen(name, wert, 92);

	if (l < 0)
		*wert = 0;
	return l < 0 ? 0 : l;
}

int __system_property_set(const char *name, const char *wert)
{
	char p[192], t[200];
	int fd;

	if (strchr(name, '/') || *name == '.' || strlen(wert) >= 92)
		return -1;
	snprintf(p, sizeof(p), "/data/props/%s", name);
	snprintf(t, sizeof(t), "/data/props/.neu%d", gettid());
	fd = open(t, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
	if (fd < 0 || write(fd, wert, strlen(wert)) < 0)
		return -1;
	close(fd);
	return rename(t, p);
}
