// Zurück-Geste: reserviert links und rechts einen Touch-Rand ([ScreenEdges] TouchTarget in kwinrc),
// damit Touches, die dort beginnen, nicht bei der App ankommen. Erkennung, Animation, Haptik und
// KEY_BACK macht der Dienst oriole-zurueck (wie Androids BackPanelController).
function nichts() {}
registerTouchScreenEdge(KWin.ElectricLeft, nichts);
registerTouchScreenEdge(KWin.ElectricRight, nichts);
