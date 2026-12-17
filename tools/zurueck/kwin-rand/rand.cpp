// SPDX-License-Identifier: GPL-2.0-or-later
//
// Regeln und Werte aus AOSP main, SystemUI EdgeBackGestureHandler.onMotionEvent():
//   - Beginn in den äußeren 30 dp (config_backGestureInset), nicht in den unteren 48 dp
//   - erkannt, sobald dx > dy und dx > 6 dp (Touch-Slop 8 dp × BACK_GESTURE_SLOP_MULTIPLIER 0,75)
//   - aufgegeben bei dy > dx und dy > 6 dp, nach 250 ms (gestures.back_timeout) oder bei einem zweiten Finger
// Abweichung: Androids Ausschlusszonen der Apps (systemGestureExclusionRects) gibt es unter Wayland nicht.
#include "rand.h"

#include "kwin/core/output.h"
#include "kwin/touch_input.h"
#include "kwin/workspace.h"

#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusServiceWatcher>

#include <cmath>

using namespace std::chrono_literals;

namespace KWin
{

static constexpr qreal DICHTE = 2.625; // Android-Dichte des Pixel 6 (420 dpi): Panel-Pixel je dp
static constexpr qreal RAND = 30 * DICHTE;
static constexpr qreal UNTEN_FREI = 48 * DICHTE;
static constexpr qreal SLOP = 21 * 0.75; // getScaledTouchSlop() = 8 dp gerundet
static constexpr auto LANGDRUCK = 250ms;

static const QString DIENST = QStringLiteral("org.oriole.Zurueck");

// Gleiche Stelle wie KWins eigene Ränder: hinter dem Sperrbildschirm, vor allem anderen
Rand::Rand()
    : InputEventFilter(InputFilterOrder::ScreenEdge)
{
    // Ohne den Dienst bliebe ein abgefangener Wisch folgenlos, dann gehört der Rand ganz der App.
    auto waechter = new QDBusServiceWatcher(DIENST, QDBusConnection::sessionBus(), QDBusServiceWatcher::WatchForOwnerChange, this);
    connect(waechter, &QDBusServiceWatcher::serviceOwnerChanged, this, [this](const QString &, const QString &, const QString &neu) {
        m_dienst = !neu.isEmpty();
    });
    const auto frage = QDBusConnection::sessionBus().interface()->asyncCall(QStringLiteral("NameHasOwner"), DIENST);
    connect(new QDBusPendingCallWatcher(frage, this), &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
        const QDBusPendingReply<bool> antwort = *w;
        m_dienst = m_dienst || (antwort.isValid() && antwort.value());
        w->deleteLater();
    });
    input()->installInputEventFilter(this);
}

bool Rand::touchDown(TouchDownEvent *event)
{
    if (input()->touch()->touchPointCount() == 1) {
        // Erster Finger. Reste einer Geste, deren Ende ein früherer Filter verschluckt hat (Sperre mitten im Wisch), verwerfen.
        beenden(QStringLiteral("Abbruch"));
    } else if (m_zustand == Zustand::Abgefangen) {
        m_verschluckt.insert(event->id);
        return true;
    } else {
        beenden({}); // zweiter Finger vor dem Erkennen: kein Zurück
        return false;
    }

    const LogicalOutput *bildschirm = workspace()->outputAt(event->pos);
    if (!m_dienst || !bildschirm) {
        return false;
    }
    m_bild = bildschirm->geometryF();
    m_skala = bildschirm->scale();
    const QPointF p = panel(event->pos);
    const qreal breite = m_bild.width() * m_skala, hoehe = m_bild.height() * m_skala;
    m_links = p.x() < RAND;
    if ((m_links || p.x() >= breite - RAND) && p.y() < hoehe - UNTEN_FREI) {
        m_zustand = Zustand::Anwaerter;
        m_finger = event->id;
        m_start = p;
        m_beginn = event->time;
    }
    return false;
}

bool Rand::touchMotion(TouchMotionEvent *event)
{
    if (m_zustand == Zustand::Aus) {
        return false;
    }
    const QPointF p = panel(event->pos);
    if (m_zustand == Zustand::Anwaerter) {
        if (event->id != m_finger) {
            return false;
        }
        const qreal dx = std::abs(p.x() - m_start.x()), dy = std::abs(p.y() - m_start.y());
        if (event->time - m_beginn > LANGDRUCK || (dy > dx && dy > SLOP)) {
            beenden({});
            return false;
        }
        if (dx <= dy || dx <= SLOP) {
            return false;
        }
        abfangen();
    }
    if (event->id == m_finger) {
        melden(QStringLiteral("Bewegt"), {p.x(), p.y()});
    }
    return true;
}

bool Rand::touchUp(TouchUpEvent *event)
{
    if (m_zustand != Zustand::Abgefangen) {
        beenden({});
        return false;
    }
    m_verschluckt.remove(event->id);
    if (event->id == m_finger) {
        m_finger.reset();
        melden(QStringLiteral("Oben"));
    }
    if (m_verschluckt.isEmpty()) {
        beenden({});
    }
    return true;
}

bool Rand::touchCancel()
{
    if (!m_eigenerAbbruch) {
        beenden(QStringLiteral("Abbruch"));
    }
    return false;
}

bool Rand::touchFrame()
{
    return m_zustand == Zustand::Abgefangen;
}

// Androids pilferPointers(): Die App bekommt einen Abbruch (wl_touch.cancel), alles Weitere bleibt hier. So macht es
// KWin selbst bei den Dreifinger-Gesten (GlobalShortcutFilter::touchDown).
void Rand::abfangen()
{
    m_eigenerAbbruch = true;
    input()->processFilters(&InputEventFilter::touchCancel);
    m_eigenerAbbruch = false;
    // KWins Filter für Fensterrahmen kennt keinen Abbruch und hielte den Finger sonst für immer fest
    input()->touch()->setDecorationPressId(-1);

    m_zustand = Zustand::Abgefangen;
    m_verschluckt = {*m_finger};
    melden(QStringLiteral("Beginn"), {m_links, m_start.x(), m_start.y(), m_bild.width() * m_skala, m_bild.height() * m_skala});
}

void Rand::beenden(const QString &meldung)
{
    if (m_zustand == Zustand::Abgefangen && m_finger && !meldung.isEmpty()) {
        melden(meldung);
    }
    m_zustand = Zustand::Aus;
    m_finger.reset();
    m_verschluckt.clear();
}

QPointF Rand::panel(const QPointF &pos) const
{
    return (pos - m_bild.topLeft()) * m_skala;
}

// Nur an den Dienst gerichtet, ohne auf eine Antwort zu warten: KWin darf hier nie stehen bleiben
void Rand::melden(const QString &name, const QVariantList &werte)
{
    QDBusMessage nachricht = QDBusMessage::createTargetedSignal(DIENST, QStringLiteral("/org/oriole/Rand"), QStringLiteral("org.oriole.Rand"), name);
    nachricht.setArguments(werte);
    QDBusConnection::sessionBus().send(nachricht);
}

} // namespace KWin

#include "moc_rand.cpp"
