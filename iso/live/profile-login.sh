# The live user starts only the read-only-preview compositor on local tty1.
if [ "$(id -un)" = noxark-live ] && [ -z "${WAYLAND_DISPLAY:-}" ] && [ -z "${DISPLAY:-}" ] && [ -z "${SSH_CONNECTION:-}" ] && [ "$(tty 2>/dev/null)" = /dev/tty1 ]; then
    /usr/local/bin/noxark-live
fi
