/* SPDX-License-Identifier: GPL-2.0 */
/*
 * Ersatz für Googles Logbuffer (google-modules/bms/misc): Meldungen gehen an
 * pr_debug (dyndbg: „module cpif +p“). Lokal für das Pixel 6.
 */
#ifndef __CPIF_COMPAT_LOGBUFFER_H__
#define __CPIF_COMPAT_LOGBUFFER_H__

#include <linux/printk.h>

struct logbuffer;

static inline struct logbuffer *logbuffer_register(const char *name)
{
	return NULL;
}

#define logbuffer_log(log, fmt, ...) \
	do { (void)(log); pr_debug("cpif: " fmt "\n", ##__VA_ARGS__); } while (0)

#endif
