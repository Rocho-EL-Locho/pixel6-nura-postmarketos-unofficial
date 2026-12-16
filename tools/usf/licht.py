"""Umgebungslicht wie Androids AutomaticBrightnessController: wann sich die maßgebliche Helligkeit der Umgebung ändert.

Werte aus dem Stock-Image des Pixel 6 (CP3A.261005.002.A1): framework-res-Overlay (config_ambient…, config_autoBrightness…)
und /vendor/etc/displayconfig. Lux-Werte gehen gewichtet über 5 s (langsam) und 50 ms (schnell) ein; erst wenn beide eine
Schwelle überschreiten und das lange genug anhält, gilt der neue Wert. Zeiten in Sekunden.
"""
STUFEN = (2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 200, 300, 400, 500, 1000, 2000, 3000, 4000)
HELLER = (5186, 4333, 3666, 2999, 2759, 2519, 2279, 2039, 1799, 799, 527, 499, 470, 517, 565, 612, 660, 708, 742, 636, 582,
          549, 369, 294, 269, 220, 220)     # Promille über dem geltenden Wert, je Stufe
DUNKLER = (525, 683, 666, 650, 640, 630, 620, 610, 600, 500, 500, 440, 385, 382, 379, 376, 373, 371, 367, 387, 397, 403, 380,
           345, 333, 283, 283)              # Promille darunter
HELLER_MIN, DUNKLER_MIN = 10.0, 2.0         # Lux, displayconfig ambientBrightnessChangeThresholds
WARTE_HELLER, WARTE_DUNKLER = 1.0, 4.0      # config_autoBrightness…LightDebounce
LANG, KURZ = 5.0, 0.05                      # ambientLightHorizonLong/Short
VORAUS = 0.1                                # AMBIENT_LIGHT_PREDICTION_TIME_MILLIS
TAKT = 0.25                                 # config_autoBrightnessLightSensorRate

# Helligkeitskurve: config_autoBrightnessLevels (davor 0) und config_autoBrightnessDisplayValuesNits
LUX = (0, 1, 2, 3, 4, 8, 12, 20, 33, 55, 90, 148, 245, 403, 665, 1097, 1808, 2981, 5000, 10000, 20000)
NITS = (5.139054775, 9.962018967, 18.34823036, 21.55068207, 24.01677895, 30.62162209, 35.09486389, 41.22496414, 47.67607117,
        55.73002243, 66.24126434, 79.67613983, 98.04727173, 125.1222, 161.6875153, 208.4885559, 264.8221436, 327.8974304,
        401.1676636, 750.0, 900.0)
# Sonnenmodus (HBM): displayconfig highBrightnessMode minimumLux; Panelstufen 2048…4095 = 550…800 Nits
# (s6e3fc3_brightness_capability). Zeitgrenze und 90 Hz überwacht der Panel-Treiber.
SONNE_AB_LUX = 10000.0
SONNE_NITS, SONNE_STUFE = (550.0, 800.0), (2048, 4095)


def schwellen(lux):
    """(heller ab, dunkler ab) zum geltenden Wert, wie HysteresisLevels."""
    i = sum(lux >= s for s in STUFEN)
    return (max(lux * (1 + HELLER[i] / 1000), lux + HELLER_MIN),
            max(min(lux * (1 - DUNKLER[i] / 1000), lux - DUNKLER_MIN), 0.0))


def sonnenstufe(lux):
    """Panelstufe im Sonnenmodus oder 0, wenn es dafür nicht hell genug ist."""
    if lux is None or lux < SONNE_AB_LUX:
        return 0
    i = min(max(k for k, x in enumerate(LUX) if x <= lux), len(LUX) - 2)
    nits = NITS[i] + (NITS[i + 1] - NITS[i]) * (lux - LUX[i]) / (LUX[i + 1] - LUX[i])
    nits = min(max(nits, SONNE_NITS[0]), SONNE_NITS[1])
    a, b = SONNE_STUFE
    return round(a + (nits - SONNE_NITS[0]) / (SONNE_NITS[1] - SONNE_NITS[0]) * (b - a))


class Umgebungslicht:
    """vorlauf: so viel früher steht ein anstehender Wechsel schon in wert() – für Empfänger, die selbst noch einmal so lange
    warten und dann den aktuellen Stand nehmen (KWin: 2 s). Fällt der Wechsel aus, gilt wieder der alte Wert."""

    def __init__(self, vorlauf=0.0):
        self.vorlauf = vorlauf
        self.proben = []            # [[Zeit, Lux]], älteste zuerst
        self.lux = None             # geltender Wert (Androids mAmbientLux)
        self.heller = self.dunkler = None
        self.gemeldet = None

    def messwert(self, t, lux):
        self.proben.append([t, lux])
        return self.pruefen(t)

    def _kuerzen(self, ab):
        # Der Sensor meldet nur Änderungen: die jüngste alte Probe gilt bis zur nächsten und bleibt deshalb erhalten.
        while len(self.proben) > 1 and self.proben[1][0] <= ab:
            self.proben.pop(0)
        if self.proben and self.proben[0][0] < ab:
            self.proben[0][0] = ab

    def mittel(self, t, spanne):
        """Gewichtetes Mittel; das Gewicht steigt linear von 0 (vor 5 s) bis jetzt."""
        def stamm(x):
            return x * (x * 0.5 + LANG)
        start = t - spanne
        erste = 0
        while erste < len(self.proben) - 1 and self.proben[erste + 1][0] <= start:
            erste += 1
        summe = gewicht = 0.0
        ende = VORAUS
        for zeit, lux in reversed(self.proben[erste:]):
            anfang = max(zeit, start) - t
            g = stamm(ende) - stamm(anfang)
            summe, gewicht, ende = summe + g * lux, gewicht + g, anfang
        return summe / gewicht

    def _seit(self, t, jenseits):
        """Seit wann liegen alle Proben ohne Unterbrechung jenseits der Schwelle?"""
        for zeit, lux in reversed(self.proben):
            if not jenseits(lux):
                break
            t = zeit
        return t

    def pruefen(self, t):
        """Regler weiterrechnen; liefert die Wartezeit bis zur nächsten nötigen Prüfung oder None."""
        if not self.proben:
            return None
        self._kuerzen(t - LANG)
        if self.lux is None:        # erster Wert nach dem Einschalten gilt sofort
            self._setzen(self.mittel(t, KURZ))
        langsam, schnell = self.mittel(t, LANG), self.mittel(t, KURZ)
        if langsam >= self.heller and schnell >= self.heller:
            ab = self._seit(t, lambda x: x > self.heller) + WARTE_HELLER
        elif langsam <= self.dunkler and schnell <= self.dunkler:
            ab = self._seit(t, lambda x: x < self.dunkler) + WARTE_DUNKLER
        else:
            ab = None
        if ab is not None and ab <= t:
            self._setzen(schnell)
            ab = None
        self.gemeldet = schnell if ab is not None and ab - t <= self.vorlauf else self.lux
        letzte = self.proben[-1][1]
        # ohne neue Probe kann sich nur etwas tun, solange die letzte jenseits einer Schwelle liegt
        return TAKT if not self.dunkler < letzte < self.heller else None

    def _setzen(self, lux):
        self.lux = lux
        self.heller, self.dunkler = schwellen(lux)
