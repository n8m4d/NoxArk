# Autenticación gráfica · NoxArk 0.9.9-preview.2

En Btrfs Assistant 3.1.0 la interfaz es de usuario normal. El helper oficial, activado por D-Bus, solicita a Polkit permiso para ver o administrar. En sesión local y activa el permiso exige autenticación administrativa; fuera de ella se deniega. La pantalla Unlock no debe saltarse esta política. No hay que iniciar el programa con sudo, pkexec o un wrapper antiguo. La autorización de administración equivale a acceso privilegiado.

## Corrección
El antiguo inicio importaba WAYLAND_DISPLAY, XDG_CURRENT_DESKTOP y HYPRLAND_INSTANCE_SIGNATURE, pero omitía XDG_SESSION_ID. Se conoce este problema de registro de sesión en hyprpolkitagent (issue #53). NoxArk ahora identifica y verifica la sesión real con logind, importa un conjunto acotado de variables en systemd de usuario y D-Bus, inicia el agente y comprueba que siga activo. Recupera una unidad fallida; si el agente previo corresponde a una sesión concluida, reinicia únicamente esa unidad. Si detecta otra sesión activa, no altera su agente. Nunca modifica reglas, PAM, grupos, permisos, ni el helper de Btrfs.

El nuevo flujo se aplica al iniciar Hyprland y abrir Snapshots desde Wofi, Maintenance o Guard; también al firewall, configuración de red y Bluetooth. Si no puede comprobar el agente, avisa y mantiene la aplicación en modo normal; otro agente válido podría estar disponible. Se conserva la autenticación del paquete al pulsar Unlock.

## Prueba en metal
1. Actualiza el perfil y vuelve a entrar a NoxArk; cierra otros diálogos de autenticación.
2. Abre Super+A → NoxArk Snapshots. Pulsa Unlock. Esperamos el diálogo de autenticación, no un acceso automático. Una contraseña incorrecta/cancelada no debe permitir cambios.
3. Si falla o no aparece el diálogo: Super+M → Seguridad → Diagnóstico de autenticación. Verifica sesión local activa, estado del agente, Polkit y acciones Btrfs. Helper inactivo puede ser normal antes de abrir la GUI. Confirma el reinicio de *tu agente gráfico* si lo deseas; vuelve a abrir Snapshots.
4. Alternativa de solo lectura: `nx-auth status` desde Kitty o `~/.local/bin/noxarkctl auth-status`. Si sigue fallando comparte la salida de `journalctl --user -u hyprpolkitagent.service -b -n 20 --no-pager` y de `systemctl status btrfs-assistant-helper.service --no-pager`, omitiendo datos que no quieras compartir.
5. Únicamente tras autenticar, verifica que aparecen las configuraciones/snapshots. No inicies scrub, balance, restauración ni borrado para esta prueba. Después de salir y entrar otra vez, repite.

No se ha comprobado aún autorización real en hardware. El parche corrige una omisión concreta y una causa plausible; si continúa la denegación, hay que examinar el registro y el estado de logind/Polkit, no relajar permisos.

Fuentes: [Btrfs Assistant 3.x packaging](https://gitlab.com/btrfs-assistant/btrfs-assistant/-/blob/main/docs/packaging.md), [política oficial del paquete Arch](https://archlinux.org/packages/extra/x86_64/btrfs-assistant/files/), [hyprpolkitagent issue #53](https://github.com/hyprwm/hyprpolkitagent/issues/53), [documentación Hyprland](https://wiki.hypr.land/hypr-ecosystem/user/hyprpolkitagent/).
