// Zurück-Geste: Wischen vom linken oder rechten Rand -> org.oriole.Zurueck.Zurueck()
function zurueck() {
    callDBus("org.oriole.Zurueck", "/", "org.oriole.Zurueck", "Zurueck");
}
registerTouchScreenEdge(KWin.ElectricLeft, zurueck);
registerTouchScreenEdge(KWin.ElectricRight, zurueck);
