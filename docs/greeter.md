# NoxArk Obsidian: Greeter y locker

## Identidad y límites

- **Greeter:** SDDM + Qt 6, tema propio `NoxArk Obsidian`, imagen Raven Eclipse (Nox-chan a la derecha), panel oscuro de ingreso a la izquierda, acentos cian/violeta, campos usuario/contraseña, selector de sesión y mensajes de error. SDDM realiza la autenticación mediante su PAM habitual; el tema no guarda contraseñas, no cambia PAM ni usa autologin.
- **Locker:** Hyprlock nativo con el mismo Raven Eclipse, hora y campo de contraseña; `Super + L`. Fondo estático, sin captura del escritorio. El bloqueo por inactividad y suspensión requiere habilitar Hypridle (opción del instalador); se solicita esperar a que se bloquee la sesión antes de dormir. Hay que verificar suspensión y desbloqueo en todos los monitores. No es una garantía de seguridad sin esa prueba.
- Los cinco wallpapers del escritorio conservan `Super + W` y su selección independiente: el greeter y locker mantienen Eclipse para una bienvenida consistente.
- El componente de login es **opcional y no modifica el gestor actual**. El inicio desde TTY sigue funcionando. No se modifica GRUB, particiones, cuentas, shell ni PAM. El tema usa archivos de sólo lectura para el usuario del greeter, no accede al directorio personal.

## Activación por etapas (Arch Linux)

Primero instala/actualiza el perfil NoxArk con tu usuario normal. Comprueba que abre desde TTY y que Kitty y el lock funcionan; conserva otra TTY disponible. Desde el ZIP de esta versión, descomprimido en una carpeta de confianza:

```bash
sha256sum -c --quiet --strict SHA256SUMS
bash noxark.sh module-install greeter
bash greeter/install-theme.sh
```

El primer comando verifica integridad, no firma de autor. El módulo instala SDDM desde Extra; el segundo script pide confirmación, copia el tema, fondo y sesión a rutas del sistema propiedad de root y rechaza destinos existentes. No activa ni reinicia SDDM. Si ya existe una instalación anterior de este tema, revisa y conserva sus archivos antes de reemplazarla manualmente. Si se interrumpe la copia, inspecciona las rutas informadas, no borres archivos automáticamente.

Prueba gráfica desde una sesión sin información sensible en pantalla:

```bash
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/noxark
```

No utilices una contraseña real en modo prueba. Usa otra TTY para salir si fuera necesario (Ctrl+Alt+F3, termina únicamente el proceso de prueba de tu usuario). Comprueba 1366×768 y 1920×1080, contraste, teclado, selección de sesión, foco y pantalla externa. La prueba no autentica realmente.

Cuando hayas confirmado que funciona y **si ya usas SDDM**, revisa `/etc/sddm.conf` y `/etc/sddm.conf.d/` para detectar una selección de tema que tenga precedencia. Sólo si no existe el archivo siguiente, puedes crear el drop-in de NoxArk:

```bash
sudo install -d -m 0755 /etc/sddm.conf.d
# No continuar si existe un archivo anterior con este nombre.
test ! -e /etc/sddm.conf.d/60-noxark.conf && test ! -L /etc/sddm.conf.d/60-noxark.conf && \
  sudo install -m 0644 greeter/60-noxark.conf /etc/sddm.conf.d/60-noxark.conf
```

Si no tienes ningún gestor de inicio gráfico, comprueba `systemctl status display-manager.service` y si la TTY funciona. Después de cerrar sesiones y guardar tu trabajo, habilita SDDM **solo si lo elegiste como gestor** con `sudo systemctl enable sddm.service` (sin `--force` ni `--now`). No deshabilites otro gestor automáticamente. Reinicia cuando estés listo y selecciona `NoxArk (Hyprland)` para el usuario que ya tiene instalado el perfil. Verifica el teclado activo del sistema: el teclado de inicio de SDDM puede diferir del teclado configurado dentro de Hyprland. El resto de sesiones permanece disponible.

## Recuperación

Si el greeter falla, entra por Ctrl+Alt+F3 y autentícate en TTY. Retira únicamente el drop-in propio después de comprobar su contenido (por ejemplo, renómbralo a `.conf.disabled`, que SDDM no lee). Si SDDM se habilitó exclusivamente para esta prueba y no quieres conservarlo, `sudo systemctl disable sddm.service` y reinicia después de guardar; no uses `--now` en una sesión activa. La sesión gráfica de NoxArk permanece iniciable desde TTY con `bash noxark.sh desktop-start`. No se desinstala el paquete, el perfil ni se toca PAM. Comprueba que `Super + L` realmente cubre todos los monitores y que una contraseña incorrecta no desbloquea; si falla, evita dejar el equipo desatendido y apaga/cierra sesión hasta corregirlo.

## Estado de validación

El diseño se entrega como código de previsualización. El arranque real, la autenticación PAM, la salida de prueba de SDDM, la restauración de sesión y el bloqueo con suspensión/reanudación requieren un entorno Arch gráfico y después hardware físico. No hay autologin ni autenticador propio.

Referencias oficiales: [SDDM Theming](https://github.com/sddm/sddm/blob/develop/docs/THEMING.md), [paquete Arch SDDM](https://archlinux.org/packages/extra/x86_64/sddm/), [Hyprlock](https://wiki.hypr.land/hypr-ecosystem/user/hyprlock/), [Hypridle](https://wiki.hypr.land/hypr-ecosystem/user/hypridle/).

**Pruebas de 0.9.4:** el tema QML se cargó y renderizó realmente en Qt 6.10.2 de manera aislada a 1366×768 y 1920×1080, con objetos ficticios que implementan la interfaz de SDDM. Se comprobó que el formulario no envía usuario vacío, delega la sesión y credenciales al objeto de prueba, borra el campo contraseña al enviar, evita doble envío y vuelve a permitir entrada al simular un rechazo. No se conectó PAM ni se intentó autenticar una cuenta. El script `tests/greeter-qt.py` reproduce la prueba con PySide6; el workflow Arch lo incluye como dependencia de pruebas, no como requisito del escritorio. El catálogo oficial confirmó SDDM 0.21.0-7 y las dependencias; `pacman` real resolvió en modo sólo impresión 457 entradas para escritorio + SDDM (782,969,058 bytes). No hubo instalación de paquetes de sistema ni arranque real de SDDM. Las pruebas de los cinco fondos y regresiones del instalador también pasaron. Las limitaciones de Hyprlock y de suspensión siguen pendientes.

La nueva tipografía del tema 0.9.8 se incluye en el origen. Si ya instalaste el tema opcional de SDDM, el perfil de usuario no reemplaza sus archivos del sistema. Revisa el tema en modo prueba y actualiza manualmente sólo si quieres, haciendo copia de seguridad; no reinicies SDDM mientras hay una sesión activa.

Para actualizar sólo la tipografía del tema ya instalado (si tienes SDDM con el tema de 0.9.7-preview.2), comprueba primero que el archivo existente coincide con la edición anterior: `sha256sum /usr/share/sddm/themes/noxark/Main.qml` debe devolver `4f22e39aecc0dafe8426bf9733595b93be8e36e732324d7a7dad1386a1cbc504`. Si no coincide, conserva tus cambios y revisa antes de sustituir. Haz una copia local del archivo original y prueba el tema nuevo en modo prueba; sólo entonces puedes copiar manualmente `greeter/noxark/Main.qml` de esta versión sobre el propio archivo de NoxArk con `sudo install -m 0644 greeter/noxark/Main.qml /usr/share/sddm/themes/noxark/Main.qml`. No reinicies SDDM durante una sesión activa; los cambios aparecen al siguiente ingreso. No se modifica PAM.

Preview.13: los doce fondos están disponibles en el gestor gráfico NoxArk Wallpapers. Las nuevas imágenes usan el mismo helper gráfico de PNG normalizado; el helper instalado y sus cinco IDs de la CLI histórica permanecen sin cambios.
