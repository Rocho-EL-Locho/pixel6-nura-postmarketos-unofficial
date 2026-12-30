# Plasma Mobile ohne Bildschirm, zum Prüfen der Oberfläche ohne Handy (siehe README.md)
FROM alpine:edge
RUN printf 'https://dl-cdn.alpinelinux.org/alpine/edge/main\nhttps://dl-cdn.alpinelinux.org/alpine/edge/community\n@testing https://dl-cdn.alpinelinux.org/alpine/edge/testing\n' > /etc/apk/repositories \
 && apk add --no-cache bash build-base coreutils dbus dbus-x11 font-noto breeze breeze-icons kwin plasma-mobile plasma-settings plasma-workspace \
    kde-cli-tools mesa-dri-gallium mesa-egl mesa-gl plasma-wayland-protocols procps py3-gobject3 python3 wayland-dev pkgconf
COPY touch.c bild.py sitzung.sh /root/
RUN cd /root && X=/usr/share/plasma-wayland-protocols/fake-input.xml && wayland-scanner client-header $X fake-input.h && wayland-scanner private-code $X fake-input.c \
 && gcc -O1 -o touch touch.c fake-input.c $(pkg-config --cflags --libs wayland-client)
CMD ["bash", "/root/sitzung.sh"]
