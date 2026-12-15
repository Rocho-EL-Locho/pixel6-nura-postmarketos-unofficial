/* usf-server.c: Googles USF-Server aus libusf.so (Stock-Vendor-Abbild) unter qemu-aarch64 laufen lassen.
 *
 * Rohnachrichten kommen über stdin, Antworten des Servers gehen über stdout, jeweils als
 *   u32 Länge, u8 Art, Bytes
 * Art (Eingang):
 *   0 = USF-Nachricht an den Server
 *   1 = nur prüfen, ob die innere Anfrage (UsfMsgReq) eine gültige StartSamplingReq trägt; Antwort Art 1: UsfErr (1 Byte)
 *   2 = Googles Client nach dem Server mit dieser UUID fragen lassen; seine Sendebytes kommen als Art 2 zurück,
 *       danach Art 1: UsfErr (1 Byte)
 *   3 = diese Nachricht über Googles UsfTransport::SendMsg schicken (Zerlegung!); Sendebytes als Art 2, danach Art 1
 * Art (Ausgang): 0 = USF-Nachricht des Servers, 1 und 2 siehe oben.
 * Bauen und starten: siehe abgleich.sh. Ohne NDK: kein Header, eigener Startcode, Symbole direkt aus libusf.so/libc.so.
 */
typedef unsigned long size_t;
typedef unsigned char u8;
typedef unsigned int u32;
struct MsgDesc { size_t laenge; const void *daten; u8 nicht_wecken; };

/* Startschritte aus usf::Init(), nur die für Server, Registry, Zeit und Sensorliste (usf::Init() selbst blockiert sich
 * außerhalb des AoC in einem der übrigen Teile) */
extern int i0(long) __asm__("_ZN3usf10UsfStatMgr4InitEv");
extern int i1(long) __asm__("_ZN3usf14UsfTextDumpMgr4InitEv");
extern int i2(long) __asm__("_ZN3usf13UsfMemPoolMgr4InitEv");
extern int i3(long) __asm__("_ZN3usf16UsfFlatBufferMgr4InitEv");
extern int i4(long) __asm__("_ZN3usf12UsfThreadMgr4InitEv");
extern int i5(long) __asm__("_ZN3usf10UsfWorkMgr4InitEPNS_19UsfThreadAttributesE");
extern int i6(long) __asm__("_ZN3usf18UsfPreconditionMgr4InitEv");
extern int i7(long) __asm__("_ZN3usf13UsfStartupMgr4InitEv");
extern int i8(long) __asm__("_ZN3usf9UsfReqMgr4InitEv");
extern int i9(long) __asm__("_ZN3usf12UsfServerMgr4InitEv");
extern int i10(long) __asm__("_ZN3usf17UsfEventServerMgr4InitEv");
extern int i11(long) __asm__("_ZN3usf10UsfStatMgr10InitServerEv");
extern int i12(long) __asm__("_ZN3usf10UsfTimeMgr4InitEv");
extern int i13(long) __asm__("_ZN3usf14UsfRegistryMgr4InitEv");
extern int i14(long) __asm__("_ZN3usf15UsfTransportMgr4InitEv");
extern int i15(long) __asm__("_ZN3usf24UsfSampleEventChannelMgr4InitEv");
extern int i16(long) __asm__("_ZN3usf12UsfSensorMgr4InitENS_24UsfSensorMgrWorkerConfigE");
static const struct { int (*f)(long); const char *name; long arg; } schritte[] = {
	{ i0, "UsfStatMgr::Init", 0 },
	{ i1, "UsfTextDumpMgr::Init", 0 },
	{ i2, "UsfMemPoolMgr::Init", 0 },
	{ i3, "UsfFlatBufferMgr::Init", 0 },
	{ i4, "UsfThreadMgr::Init", 0 },
	{ i5, "UsfWorkMgr::Init", 0 },
	{ i6, "UsfPreconditionMgr::Init", 0 },
	{ i7, "UsfStartupMgr::Init", 0 },
	{ i8, "UsfReqMgr::Init", 0 },
	{ i9, "UsfServerMgr::Init", 0 },
	{ i10, "UsfEventServerMgr::Init", 0 },
	{ i11, "UsfStatMgr::InitServer", 0 },
	{ i12, "UsfTimeMgr::Init", 0 },
	{ i13, "UsfRegistryMgr::Init", 0 },
	{ i14, "UsfTransportMgr::Init", 0 },
	{ i15, "UsfSampleEventChannelMgr::Init", 0 },
	{ i16, "UsfSensorMgr::Init", 1 },
};
extern int client_create(void **ref, int heap)
	__asm__("_ZN3usf26UsfLoopbackTransportClient6CreateEPN8refcount10reffed_ptrINS_18UsfTransportClientEEENS_11UsfHeapEnumE");
extern int client_connect(void *c) __asm__("_ZN3usf26UsfLoopbackTransportClient7ConnectEv");
extern void set_max(void *c, size_t n) __asm__("_ZN3usf26UsfLoopbackTransportClient13SetMaxMsgSizeEm");
extern int client_send(void *c, struct MsgDesc *d) __asm__("_ZN3usf26UsfLoopbackTransportClient14SendLimitedMsgEPNS_7MsgDescE");
extern int server_send(void *s, struct MsgDesc *d) __asm__("_ZN3usf26UsfLoopbackTransportServer14SendLimitedMsgEPNS_7MsgDescE");
extern int get_start(void *req, const void **msg)
	__asm__("_ZN3usf18UsfServerReqGetMsgEPNS_12UsfServerReqEPPKNS_22UsfMsgStartSamplingReqE");
extern int frage_server(void *c, const void *uuid, u32 *handle)
	__asm__("_ZN3usf18UsfClientGetServerEPNS_18UsfTransportClientEPKNS_7UsfUuidEPj");
extern int transport_send(void *c, struct MsgDesc *d) __asm__("_ZN3usf12UsfTransport7SendMsgEPNS_7MsgDescE");
extern int log_level __asm__("_ZN3usf9UsfLogMgr10log_level_E");

extern long read(int, void *, size_t), write(int, const void *, size_t);
extern void *malloc(size_t); extern void free(void *);
extern void *memcpy(void *, const void *, size_t);
extern int dprintf(int, const char *, ...);
extern void exit(int) __attribute__((noreturn));
extern int usleep(u32);
extern void __libc_init(void *, void (*)(void), int (*)(int, char **, char **), void *) __attribute__((noreturn));

/* Der Server-Teil von libusf sperrt manche Mutexe doppelt. In der Firmware sind sie rekursiv, in der Android-Bibliothek
 * (wo dieser Teil nie läuft) einfache std::mutex → Selbstblockade. Deshalb vor dem ersten Sperren auf rekursiv stellen:
 * bionic hält den Typ in den Bits 14/15 der ersten 16 Bit, 0 = einfach und frei, 0x4000 = rekursiv und frei. */
extern int pthread_mutex_lock(void *);
__attribute__((visibility("default"))) void mutex_lock(void *m) __asm__("_ZNSt3__15mutex4lockEv");
void mutex_lock(void *m)
{
	unsigned short einfach = 0;
	__atomic_compare_exchange_n((unsigned short *)m, &einfach, 0x4000, 0, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST);
	pthread_mutex_lock(m);
}

/* vor liblog: Meldungen von libusf nach stderr statt an logd */
extern int vdprintf(int, const char *, __builtin_va_list);
__attribute__((visibility("default"))) int __android_log_print(int stufe, const char *marke, const char *fmt, ...)
{
	__builtin_va_list ap;
	dprintf(2, "[%d %s] ", stufe, marke);
	__builtin_va_start(ap, fmt); vdprintf(2, fmt, ap); __builtin_va_end(ap);
	return dprintf(2, "\n");
}

static int aus(int art, const void *d, size_t n)
{
	u8 *b = malloc(n + 5);
	u32 l = n;
	memcpy(b, &l, 4); b[4] = art; memcpy(b + 5, d, n);
	long r = write(1, b, n + 5);		/* ein write: Antworten aus verschiedenen Fäden bleiben ganz */
	free(b);
	return r == (long)n + 5 ? 0 : 14;
}

static volatile int original;		/* 2: Googles Client wartet auf die Antwort, 3: nur mitschneiden */

static int server_ausgang(void *s, struct MsgDesc *d)
{
	return original == 2 ? server_send(s, d) : aus(0, d->daten, d->laenge);
}

static int client_ausgang(void *c, struct MsgDesc *d)
{
	aus(2, d->daten, d->laenge);
	return original == 2 ? client_send(c, d) : 0;
}

/* vtable kopieren und den Eintrag „alt“ durch „neu“ ersetzen */
static void umhaengen(void **obj, void **vt, void *alt, void *neu)
{
	int n = 0;
	memcpy(vt, *obj, 48 * sizeof(void *));
	for (int i = 0; i < 48; i++) if (vt[i] == alt) { vt[i] = neu; n++; }
	if (n != 1) { dprintf(2, "SendLimitedMsg %d-mal in der vtable\n", n); exit(2); }
	*obj = vt;
}

static int lies(void *p, size_t n)
{
	for (size_t i = 0; i < n;) {
		long r = read(0, (u8 *)p + i, n - i);
		if (r <= 0) return -1;
		i += r;
	}
	return 0;
}

static int haupt(int argc, char **argv, char **envp)
{
	(void)argv; (void)envp;
	void *c = 0, *vt[48], *vtc[48];
	if (argc > 1) log_level = 1;
	int e = 0;
	for (u32 i = 0; !e && i < sizeof(schritte) / sizeof(*schritte); i++) {
		if (argc > 1) dprintf(2, "%s\n", schritte[i].name);
		e = schritte[i].f(schritte[i].arg);
		if (e) dprintf(2, "%s = %d\n", schritte[i].name, e);
	}
	if (!e) e = client_create(&c, 0);
	dprintf(2, "Client = %d %p\n", e, c);
	if (e) exit(1);
	if (!*(void **)((u8 *)c + 0x188)) dprintf(2, "Connect = %d\n", client_connect(c));
	umhaengen(*(void ***)((u8 *)c + 0x188), vt, (void *)server_send, (void *)server_ausgang);
	umhaengen((void **)c, vtc, (void *)client_send, (void *)client_ausgang);
	set_max(c, 0x3f4);			/* wie EfwTransportClient: 1012 Byte je Nachricht */
	dprintf(2, "bereit\n");
	for (;;) {
		struct { u32 l; u8 art; } __attribute__((packed)) k;
		if (lies(&k, 5)) break;
		u8 *d = malloc(k.l + 8);
		if (lies(d, k.l)) break;
		if (k.art == 1) {
			void *req[8] = { 0 }; const void *m = 0;
			req[3] = d + *(u32 *)d;		/* UsfServerReq +0x18 = UsfMsgReq */
			u8 r = get_start(req, &m);
			aus(1, &r, 1);
		} else if (k.art == 2 || k.art == 3) {
			struct MsgDesc md = { k.l, d, 0 };
			u32 h = 0;
			original = k.art;
			u8 r = k.art == 2 ? frage_server(c, d, &h) : transport_send(c, &md);
			original = 0;
			aus(1, &r, 1);
		} else {
			struct MsgDesc md = { k.l, d, 0 };
			client_send(c, &md);
		}
		free(d);
	}
	usleep(200000);
	exit(0);
}

static void *leer[2];
static void *const strukturen[8] = { leer, leer, leer, 0, 0, 0, 0, 0 };
__attribute__((used)) static void anfang(void *sp) { __libc_init(sp, 0, haupt, (void *)strukturen); }
__asm__(".globl _start\n_start:\n mov x0, sp\n b anfang\n");
