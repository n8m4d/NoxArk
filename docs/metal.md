# Ensayo de aceptación en hardware físico

Antes de instalar, conserva tu copia de seguridad y comprueba que puedes entrar en otra TTY. Si ya usas otro escritorio, cierra esa sesión. Mantén su acceso disponible. Usa Arch actualizado, con red y gráficos funcionando. No se fuerzan variables de Mesa ni opciones de VirtualBox.

1. Extrae el paquete en una carpeta nueva. Ejecuta `bash noxark.sh plan --kb us-intl`. Puedes elegir también latam, es o us. La consulta usa las bases locales de pacman. No comprueba la conectividad de los mirrors ni calcula el tamaño de las dependencias transitivas.
2. Revisa los paquetes y conflictos de audio. Si ya usas PulseAudio, no confirmes una sustitución que no quieras realizar. Actualiza Arch por separado y reinicia si es necesario antes de instalar.
3. Desde la misma carpeta, en TTY, ejecuta `bash noxark.sh install --kb us-intl`. Confirma con s. El instalador abre el escritorio al finalizar. Para comprobar antes del arranque, usa desktop-deps y desktop-install por separado, seguidos de desktop-verify y desktop-start. El instalador descarga los plugins externos de Yazi durante el despliegue. Si hay un perfil idéntico intacto lo reutiliza.
4. Comprueba Super+Q, E, F, A y C. Ejecuta `nx-profile label` y `~/.local/bin/noxarkctl doctor`. Comprueba audio, indicadores y monitores. Guarda los resultados en privado.
5. Cambia entre los cuatro perfiles con Super+Shift+M. Pulsa Super+M para Maintenance y Super+P en cada uno. Repite tres veces. En Clase, prueba las notificaciones antes de compartir pantalla. Al salir de Clase, Mako puede mostrar las pendientes. El tamaño de letra se aplica a las nuevas terminales.
6. Prueba Super+L después de guardar tu trabajo y verificar el teclado y la contraseña de tu cuenta. Desbloquea e inicia de nuevo la sesión dos veces. Verifica el perfil elegido y que haya una sola barra por monitor.
7. Solo después de probar el desbloqueo, para habilitar el bloqueo tras diez minutos de inactividad, ejecuta dentro de NoxArk `touch "$NOXARK_HOME/../idle.enabled"` y vuelve a entrar. Para desactivarlo, retira únicamente ese marcador y reinicia la sesión. Prueba la suspensión por separado. No se ha validado todavía el bloqueo al suspender.
8. Para volver al despliegue anterior, sal del escritorio y ejecuta `~/.local/bin/noxarkctl rollback` y luego `~/.local/bin/noxarkctl desktop-start`. Si no hay perfil anterior, utiliza tu inicio de sesión habitual. El rollback no revierte paquetes ni preferencias.

Las comprobaciones locales simulan los servicios, el catálogo de paquetes y la llamada al compositor. No demuestran que un monitor, el desbloqueo, una tarjeta de audio o la GPU funcionen en tu equipo.

### 0.9.4 — Identidad de entrada, bloqueo y fondos

- Recorrer cinco fondos con Super + W, reinicio de sesión, monitor externo, sin procesos swaybg ajenos afectados.
- Hyprlock (Super + L): Raven Eclipse, hora, prueba de contraseña incorrecta y correcta, todos los monitores y teclado; verificar que no se muestre el escritorio. Con Hypridle habilitado, cerrar la tapa y reanudar; comprobar bloqueo antes de dejar el equipo sin vigilancia.
- SDDM opcional: probar primero en modo prueba, después activar únicamente en instalación de laboratorio donde SDDM sea el gestor elegido. Comprobar inicio con NoxArk y otras sesiones, rechazo de credenciales erróneas, liberación del foco, teclado, ambos tamaños de pantalla y recuperación por TTY. No dar por probada la autenticación antes de realizar estos pasos.

### 0.9.5 — teclado y prevalidación

Antes de bloquear la sesión, prueba en un editor sin escribir contraseñas reales: apóstrofo y espacio produce apóstrofo, apóstrofo y e produce é, tilde y n produce ñ. Contrasta la distribución en el greeter y TTY. `desktop-verify` usa el verificador del Hyprland instalado sin abrir el escritorio; conserva la TTY de emergencia y verifica después la GPU y el lock.

### 0.9.6 — selector gráfico

Super + A abre Wofi: elige NoxArk Keyboard. Cambia a US estándar o Latam, usa texto ficticio, vuelve a US International, vuelve a abrir la app, reinicia sesión y verifica el mapa. Después prueba Hyprlock y teclado externo. No pruebes contraseñas en el campo de texto. Comprueba que rollback vuelve a la distribución del perfil anterior; si falla la aplicación del mapa, no bloquees el equipo hasta recuperar sesión.


### 0.9.8 — Obsidian Legible

Verifica `desktop-deps` antes de `desktop-update`. Comprueba la fuente 16 en Kitty (`fc-match 'CaskaydiaMono Nerd Font Mono:style=SemiBold'`), el teclado, todos los botones de Waybar, Wofi, Code - OSS con sus colores y sin extensiones preinstaladas, y Snapshots con Btrfs Assistant o Timeshift. Prueba Guard únicamente con un archivo inocuo; si falla el sandbox, no debe abrir shell anfitriona. No actives firewall, restaures snapshots ni pruebes actualizaciones de firmware en el equipo principal como parte de esta prueba; configura sólo en banco de pruebas con respaldo. Confirma legibilidad real en 1366×768 y 1920×1080. Comprueba audio, reinicio, suspensión y desbloqueo.
