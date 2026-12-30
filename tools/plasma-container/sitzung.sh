#!/bin/bash
# im Container: Sitzung starten und laufen lassen. Umgebung für weitere Programme danach in /root/env.sh, Protokolle in /root/*.log
export HOME=/root/h XDG_RUNTIME_DIR=/tmp/xr XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 LANG=C.UTF-8
export KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 QT_QPA_PLATFORMTHEME=KDE
export QT_QUICK_CONTROLS_STYLE=org.kde.breeze QT_QUICK_CONTROLS_MOBILE=true PLASMA_PLATFORM=phone:handset PLASMA_DEFAULT_SHELL=org.kde.plasma.mobileshell
export XDG_CONFIG_HOME=$HOME/.config XDG_CONFIG_DIRS="$HOME/.config/plasma-mobile:/etc/xdg"
mkdir -p "$XDG_CONFIG_HOME" $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
printf '[InitialStart]\nwizardRun=true\n' > "$XDG_CONFIG_HOME/plasmamobilerc"
cat > /root/innen.sh <<'I'
#!/bin/bash
env | grep -E '^(DBUS_SESSION|HOME|XDG_|QT_|KWIN_|PLASMA|LANG|KDE)' | sed "s/^\([A-Z_0-9]*\)=\(.*\)$/export \1='\2'/" > /root/env.sh
QT_QPA_PLATFORM=offscreen plasma-mobile-envmanager --apply-settings > /root/env.log 2>&1
kwin_wayland --virtual --width 393 --height 873 --no-lockscreen --no-global-shortcuts --socket wayland-t > /root/kwin.log 2>&1 &
for i in $(seq 100); do [ -S $XDG_RUNTIME_DIR/wayland-t ] && break; sleep 0.1; done
export WAYLAND_DISPLAY=wayland-t QT_QPA_PLATFORM=wayland; echo "export WAYLAND_DISPLAY=wayland-t QT_QPA_PLATFORM=wayland" >> /root/env.sh
($(ls /usr/lib/libexec/kactivitymanagerd /usr/libexec/kactivitymanagerd 2>/dev/null | head -1) > /root/kam.log 2>&1 &)
sleep 1
plasmashell -p org.kde.plasma.mobileshell > /root/shell.log 2>&1 &
sleep 3; (/root/touch $(printf "s2000000 %.0s" $(seq 80)) &)   # hält das Eingabegerät offen, sonst gilt das Gerät als eines ohne Touchscreen
wait
I
exec dbus-run-session bash /root/innen.sh
