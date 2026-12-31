#!/usr/bin/env python3
"""Render the real QML using Qt6 and mocked SDDM objects; no real authentication."""
import os
import shutil
import sys
import tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
from PySide6.QtCore import QObject, Property, Signal, Slot, QAbstractListModel, QModelIndex, Qt, QByteArray, QUrl, QMetaObject
from PySide6.QtGui import QGuiApplication, QFontDatabase
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

class User(QObject):
    lastUser = Property(str, lambda self: "demo", constant=True)

class Sessions(QAbstractListModel):
    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 2
    def roleNames(self):
        return {Qt.UserRole: QByteArray(b"name")}
    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.UserRole:
            return ["NoxArk (Hyprland)", "Hyprland"][index.row()]
        return None
    lastIndex = Property(int, lambda self: 0, constant=True)

class Login(QObject):
    loginFailed = Signal()
    loginSucceeded = Signal()
    def __init__(self):
        super().__init__()
        self.calls = []
    @Slot(str, str, int)
    def login(self, user, password, session):
        # Never use real credentials in this test.
        self.calls.append((user, password, session))

base = Path(__file__).resolve().parents[1]
app=QGuiApplication([])
if os.environ.get("NOXARK_TEST_FONT_DIR"):
    for font in Path(os.environ["NOXARK_TEST_FONT_DIR"]).glob("*.ttf"):
        assert QFontDatabase.addApplicationFont(str(font)) >= 0
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    shutil.copy(base/'greeter/noxark/Main.qml', d/'Main.qml')
    shutil.copy(base/'assets/wallpaper-eclipse.png', d/'background.png')
    view=QQuickView()
    mock=Login(); users=User(); sessions=Sessions()
    ctx=view.rootContext()
    ctx.setContextProperty('sddm',mock)
    ctx.setContextProperty('userModel',users)
    ctx.setContextProperty('sessionModel',sessions)
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.setSource(QUrl.fromLocalFile(str(d/'Main.qml')))
    if view.status() != QQuickView.Ready:
        raise SystemExit('\n'.join(e.toString() for e in view.errors()))
    view.resize(1366,768);view.show();QTest.qWait(400)
    root=view.rootObject()
    user=root.findChild(QObject, 'username'); password=root.findChild(QObject,'password'); session=root.findChild(QObject,'session')
    assert user.property('text')=='demo' and session.property('currentIndex')==0
    user.setProperty('text','')
    assert QMetaObject.invokeMethod(root,'authenticate')
    assert not mock.calls
    user.setProperty('text','demo')
    password.setProperty('text','fictitious-test')
    assert QMetaObject.invokeMethod(root,'authenticate')
    assert mock.calls==[('demo','fictitious-test',0)] and password.property('text')=='' and root.property('pending')
    assert QMetaObject.invokeMethod(root,'authenticate')
    assert len(mock.calls)==1
    mock.loginFailed.emit();QTest.qWait(20)
    assert not root.property('pending') and 'Sign-in failed' in root.property('notice')
    root.setProperty('notice','')
    if len(sys.argv)>1:
        dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
        for w,h in ((1366,768),(1920,1080)):
            view.resize(w,h);QTest.qWait(250)
            shot=view.grabWindow()
            assert not shot.isNull() and shot.width()==w and shot.height()==h
            assert shot.save(str(dest/f'NoxArk_greeter_{w}x{h}.png'))
    view.close()
    view.setSource(QUrl())
print('OK · QML Qt6 cargado, autenticación simulada, rechazo, contraseña borrada, bloqueo de doble envío y render en dos resoluciones')
