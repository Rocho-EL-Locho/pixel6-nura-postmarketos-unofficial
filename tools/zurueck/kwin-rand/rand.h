// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include "kwin/input.h"
#include "kwin/input_event.h"
#include "kwin/plugin.h"

#include <QPointF>
#include <QRectF>
#include <QSet>
#include <QVariantList>

namespace KWin
{

/**
 * Zurück-Geste wie Androids EdgeBackGestureHandler: Eine Berührung am linken oder rechten Rand geht zunächst an die
 * App. Erst wenn sie sich als waagerechter Wisch herausstellt, bricht KWin sie dort ab (Androids pilferPointers) und
 * meldet den weiteren Verlauf dem Dienst oriole-zurueck, der Pfeil, Haptik und KEY_BACK macht.
 */
class Rand : public Plugin, public InputEventFilter
{
    Q_OBJECT

public:
    Rand();

    bool touchDown(TouchDownEvent *event) override;
    bool touchMotion(TouchMotionEvent *event) override;
    bool touchUp(TouchUpEvent *event) override;
    bool touchCancel() override;
    bool touchFrame() override;

private:
    enum class Zustand {
        Aus, // keine Geste, alles geht an die App
        Anwaerter, // am Rand aufgesetzt, die App sieht die Berührung noch
        Abgefangen, // Wisch erkannt, die App sieht nichts mehr, bis alle Finger weg sind
    };

    void abfangen();
    void beenden(const QString &meldung);
    QPointF panel(const QPointF &pos) const;
    void melden(const QString &name, const QVariantList &werte = {});

    Zustand m_zustand = Zustand::Aus;
    bool m_dienst = false; // oriole-zurueck läuft
    bool m_eigenerAbbruch = false;
    bool m_links = false;
    std::optional<qint32> m_finger; // Finger der Geste
    QSet<qint32> m_verschluckt; // Finger, von denen die App nichts sieht
    QPointF m_start; // Panel-Pixel
    std::chrono::microseconds m_beginn{0};
    QRectF m_bild; // Bildschirm in logischen Pixeln
    qreal m_skala = 1;
};

} // namespace KWin
