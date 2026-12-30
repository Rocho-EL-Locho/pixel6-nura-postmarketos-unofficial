/* fake touch for kwin_wayland --virtual: touch "d 0 x y" "m 0 x y" "u 0" "s ms" "c" "f" ... one argument per step */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <wayland-client.h>
#include "fake-input.h"
static struct org_kde_kwin_fake_input *fi;
static void add(void *d, struct wl_registry *r, uint32_t n, const char *i, uint32_t v) {
    if (!strcmp(i, "org_kde_kwin_fake_input")) fi = wl_registry_bind(r, n, &org_kde_kwin_fake_input_interface, v < 4 ? v : 4);
}
static void del(void *d, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener L = {add, del};
int main(int argc, char **argv) {
    struct wl_display *d = wl_display_connect(NULL);
    if (!d) return puts("no display"), 1;
    wl_registry_add_listener(wl_display_get_registry(d), &L, NULL);
    wl_display_roundtrip(d);
    if (!fi) return puts("no fake input"), 2;
    org_kde_kwin_fake_input_authenticate(fi, "test", "test");
    wl_display_roundtrip(d);
    for (int i = 1; i < argc; i++) {
        int id = 0; double x = 0, y = 0, x2 = 0, y2 = 0;
        char *a = argv[i];
        if (a[0] == 's') { usleep(1000 * atoi(a + 1)); continue; }
        if (a[0] == 'd' && sscanf(a + 1, "%d %lf %lf", &id, &x, &y) == 3) org_kde_kwin_fake_input_touch_down(fi, id, wl_fixed_from_double(x), wl_fixed_from_double(y));
        else if (a[0] == 'm' && sscanf(a + 1, "%d %lf %lf", &id, &x, &y) == 3) org_kde_kwin_fake_input_touch_motion(fi, id, wl_fixed_from_double(x), wl_fixed_from_double(y));
        else if (a[0] == 'u') { sscanf(a + 1, "%d", &id); org_kde_kwin_fake_input_touch_up(fi, id); }
        else if (a[0] == 'k') { int c; for (char *q = strtok(a + 1, " "); q; q = strtok(NULL, " ")) { c = atoi(q); org_kde_kwin_fake_input_keyboard_key(fi, abs(c), c > 0); wl_display_roundtrip(d); usleep(20000); } }
        else if (a[0] == 'c') org_kde_kwin_fake_input_touch_cancel(fi);
        else if (a[0] == 'w' && sscanf(a + 1, "%d %lf %lf %lf %lf", &id, &x, &y, &x2, &y2) == 5) { /* whole swipe in 200 ms */
            org_kde_kwin_fake_input_touch_down(fi, id, wl_fixed_from_double(x), wl_fixed_from_double(y)); org_kde_kwin_fake_input_touch_frame(fi); wl_display_roundtrip(d); usleep(30000);
            for (int k = 1; k <= 12; k++) { org_kde_kwin_fake_input_touch_motion(fi, id, wl_fixed_from_double(x + (x2 - x) * k / 12), wl_fixed_from_double(y + (y2 - y) * k / 12)); org_kde_kwin_fake_input_touch_frame(fi); wl_display_roundtrip(d); usleep(16000); }
            org_kde_kwin_fake_input_touch_up(fi, id);
        } else if (a[0] == 'W' && sscanf(a + 1, "%d %lf %lf %lf %lf", &id, &x, &y, &x2, &y2) == 5) { /* slow: 0.9 s */
            org_kde_kwin_fake_input_touch_down(fi, id, wl_fixed_from_double(x), wl_fixed_from_double(y)); org_kde_kwin_fake_input_touch_frame(fi); wl_display_roundtrip(d); usleep(30000);
            for (int k = 1; k <= 30; k++) { org_kde_kwin_fake_input_touch_motion(fi, id, wl_fixed_from_double(x + (x2 - x) * k / 30), wl_fixed_from_double(y + (y2 - y) * k / 30)); org_kde_kwin_fake_input_touch_frame(fi); wl_display_roundtrip(d); usleep(30000); }
            org_kde_kwin_fake_input_touch_up(fi, id);
        } else return printf("? %s\n", a), 3;
        org_kde_kwin_fake_input_touch_frame(fi);
        wl_display_roundtrip(d);
    }
    wl_display_roundtrip(d);
    return 0;
}
