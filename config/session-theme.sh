# Only exported inside NoxArk sessions and application launchers.
# Qt configuration follows the XDG fallback; existing personal qt5ct/qt6ct settings win.
export GTK_THEME=NoxArk-Obsidian:dark
export QT_QPA_PLATFORMTHEME=qt5ct:qt6ct

# English messages in NoxArk only, without editing the machine locale or keyboard.
unset LC_ALL
export LANGUAGE=en
if locale -a 2>/dev/null | grep -Eiq '^en_US\.(utf8|utf-8)$'; then
  export LANG=en_US.UTF-8 LC_MESSAGES=en_US.UTF-8
else
  export LANG=C.UTF-8 LC_MESSAGES=C.UTF-8
fi
