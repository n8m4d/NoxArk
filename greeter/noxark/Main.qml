import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    color: "#090C14"
    width: 1920
    height: 1080
    property string notice: ""
    property bool pending: false
    function authenticate() {
        if (pending || username.text.trim().length === 0 || session.currentIndex < 0) return
        pending = true
        notice = "Verificando…"
        var secret = password.text
        password.clear()
        sddm.login(username.text.trim(), secret, session.currentIndex)
    }
    Connections {
        target: sddm
        function onLoginFailed() { root.pending = false; root.notice = "No se pudo iniciar sesión. Revisa tus datos."; password.forceActiveFocus() }
        function onLoginSucceeded() { root.notice = "Iniciando NoxArk…" }
    }
    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("background.png")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Rectangle { anchors.fill: parent; color: "#30070A12" }
    Rectangle {
        id: card
        width: Math.min(480, root.width - 32)
        height: fields.implicitHeight + 56
        x: root.width >= 850 ? Math.max(16, root.width * 0.07) : (root.width - width) / 2
        y: Math.max(12, (root.height - height) / 2)
        radius: 24
        color: "#FC090C16"
        border.color: "#8755D8"
        border.width: 1
        ColumnLayout {
            id: fields
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            anchors.margins: 28
            spacing: 10
            Text { text: "N O X A R K"; color: "#00E5FF"; font.family: "CaskaydiaMono Nerd Font"; font.pixelSize: 28; font.bold: true }
            Text { text: "O B S I D I A N  /  ACCESO"; color: "#C09BFF"; font.family: "CaskaydiaMono Nerd Font"; font.weight: Font.DemiBold; font.pixelSize: 15 }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#4B326C" }
            Text { text: "Usuario"; color: "#E6EDF7"; font.family: "CaskaydiaMono Nerd Font"; font.weight: Font.DemiBold; font.pixelSize: 16 }
            TextField {
                id: username; objectName: "username"; Layout.fillWidth: true; implicitHeight: 48; font.family: "CaskaydiaMono Nerd Font"; font.pixelSize: 16; font.weight: Font.DemiBold
                color: "#E6EDF7"; text: userModel.lastUser || ""; placeholderText: "Usuario"; placeholderTextColor: "#7E86A3"
                selectByMouse: true; enabled: !root.pending
                background: Rectangle { radius: 8; color: "#121626"; border.color: username.activeFocus ? "#00E5FF" : "#494663" }
                onAccepted: password.forceActiveFocus()
            }
            Text { text: "Contraseña"; color: "#E6EDF7"; font.family: "CaskaydiaMono Nerd Font"; font.weight: Font.DemiBold; font.pixelSize: 16 }
            TextField {
                id: password; objectName: "password"; Layout.fillWidth: true; implicitHeight: 48; font.family: "CaskaydiaMono Nerd Font"; font.pixelSize: 16; font.weight: Font.DemiBold
                placeholderText: "Contraseña"; placeholderTextColor: "#7E86A3"; color: "#E6EDF7"; echoMode: TextInput.Password
                inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                enabled: !root.pending
                background: Rectangle { radius: 8; color: "#121626"; border.color: password.activeFocus ? "#00E5FF" : "#494663" }
                onAccepted: root.authenticate()
            }
            Text { text: "Sesión"; color: "#E6EDF7"; font.family: "CaskaydiaMono Nerd Font"; font.weight: Font.DemiBold; font.pixelSize: 16 }
            ComboBox {
                id: session; objectName: "session"; Layout.fillWidth: true; implicitHeight: 48; font.family: "CaskaydiaMono Nerd Font"; font.pixelSize: 16; font.weight: Font.DemiBold
                model: sessionModel; textRole: "name"; currentIndex: sessionModel && sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
                palette.button: "#121626"; palette.buttonText: "#E6EDF7"
                palette.base: "#121626"; palette.text: "#E6EDF7"
                palette.highlight: "#8755D8"; palette.highlightedText: "#FFFFFF"
                background: Rectangle { radius: 8; color: "#121626"; border.color: session.activeFocus ? "#00E5FF" : "#494663" }
                enabled: !root.pending
            }
            Text { text: root.notice; color: "#C09BFF"; Layout.fillWidth: true; wrapMode: Text.WordWrap; font.family: "CaskaydiaMono Nerd Font"; font.weight: Font.DemiBold; font.pixelSize: 15 }
            Button {
                Layout.fillWidth: true; implicitHeight: 48
                text: "Entrar"; enabled: !root.pending && username.text.trim().length > 0 && session.currentIndex >= 0
                contentItem: Text { text: parent.text; font.family: "CaskaydiaMono Nerd Font"; font.pixelSize: 16; color: "#090C14"; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                background: Rectangle { color: parent.enabled ? "#00D9EA" : "#494663"; radius: 8 }
                onClicked: root.authenticate()
            }
        }
    }
    Component.onCompleted: username.text.length ? password.forceActiveFocus() : username.forceActiveFocus()
}
