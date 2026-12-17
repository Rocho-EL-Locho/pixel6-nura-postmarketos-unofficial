# tools/usf

Der Sensor-Dienst, das Werkzeug `oriole-usf` (früher `usf.py`), ihre Tests und der Abgleich gegen Googles `libusf.so` sind
seit 2026-12-17 ein eigenes Repo: [oriole-sensors](https://github.com/Rocho-EL-Locho/oriole-sensors), auf dem x1 unter
`~/Projekte/oriole/oriole-sensors`, als Paket `oriole-sensors` ab Gerät r70. Den Abgleich startet dort
`conformance/check.sh` mit `USF_ROOT=quellen/usf-rea/root USF_STOCK_REGISTRY=quellen/usf-rea/registry/sensors/registry`.

Hier liegen nur noch die Plasma-Teile, bis sie nach `oriole-plasma` umziehen (Kopien aus dem Gerätepaket):
`oriole-helligkeit-vorgabe` (Androids Helligkeitskurve für KWin, Test `test_vorgabe.py`), `plasma-kwin_wayland-oriole.conf`
und `kwinrc`.
