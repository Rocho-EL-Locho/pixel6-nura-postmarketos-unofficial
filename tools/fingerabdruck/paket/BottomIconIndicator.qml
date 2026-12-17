// SPDX-FileCopyrightText: 2023-2024 Devin Lin <devin@kde.org>
// SPDX-License-Identifier: GPL-2.0-or-later
// Pixel 6 (lokal, finger-google-oriole): Das Fingerabdrucksymbol sitzt über dem Sensor im Display
// (Mitte 540/1769 von 1080×2400, Durchmesser 226) statt am unteren Rand. Sonst wie plasma-mobile 6.8.4.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import org.kde.kirigami as Kirigami

Loader {
    id: root
    asynchronous: true

    property var lockScreenState

    sourceComponent: {
        if (lockScreenState.isFingerprintSupported) {
            return fingerprintIcon;
        } else {
            return scrollUpIcon;
        }
    }

    Component {
        id: scrollUpIcon

        Kirigami.Icon {
            implicitWidth: Kirigami.Units.iconSizes.small
            implicitHeight: Kirigami.Units.iconSizes.small

            Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
            source: "arrow-up"
        }
    }

    Component {
        id: fingerprintIcon

        Item {
            readonly property real bildHoehe: root.parent ? root.parent.height : 0
            readonly property bool hochkant: root.parent && root.parent.width < bildHoehe
            readonly property real durchmesser: hochkant ? bildHoehe * 226 / 2400 : Kirigami.Units.iconSizes.medium

            implicitWidth: durchmesser
            implicitHeight: durchmesser

            Rectangle {
                anchors.fill: parent
                radius: width / 2
                color: Qt.rgba(0, 0, 0, 0.45)
                border.width: 1
                border.color: Qt.rgba(1, 1, 1, 0.35)

                // vom unteren Rand zum Sensor; beim Hochwischen läuft das Symbol mit
                transform: Translate {
                    y: hochkant ? bildHoehe * 1769 / 2400 - (bildHoehe - Kirigami.Units.gridUnit - durchmesser / 2) : 0
                }

                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: parent.width * 0.55
                    height: width
                    source: 'fingerprint-symbolic'
                    Kirigami.Theme.inherit: false
                    Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
                }
            }
        }
    }
}
