# NoxArk

**Arch Linux · Hyprland · Desktop Preview 0.9.9-preview.5**

NoxArk convierte una instalación mínima de Arch Linux en un escritorio para trabajar en ciberseguridad. Integra un entorno gráfico en tonos cian y violeta, terminal, editor y explorador de archivos. La instalación conserva el arranque de Arch y guarda el perfil por separado.

![Maqueta del escritorio con Waybar y dock](referencias/NoxArk_Escritorio.png)

## Instalación rápida

Desde una **TTY local de Arch Linux x86_64 actualizado** con systemd, cuenta normal con sudo, conexión a internet y gráficos Wayland. Usa la aceleración predeterminada. Consulta [Pruebas en hardware físico](docs/metal.md).

Si descargaste el ZIP, extráelo en una carpeta nueva. Desde ella ejecuta

```bash
bash noxark.sh plan --kb us-intl
bash noxark.sh install --kb us-intl
```

US International (`us-intl`) es el predeterminado de instalaciones nuevas. También puedes elegir `latam`, `es` o `us` (US sin teclas muertas). Una actualización sin `--kb` conserva la selección anterior. El archivo personal local.lua tiene prioridad. Para instalar desde GitHub, comprueba primero que la rama principal contiene esta versión.

Copia y pega esta línea completa. Descarga la rama principal de [n8m4d/NoxArk](https://github.com/n8m4d/NoxArk) en una carpeta nueva.

```bash
sudo pacman -S --needed git && git clone --depth 1 https://github.com/n8m4d/NoxArk.git ~/NoxArk-src && cd ~/NoxArk-src && grep -Fxq "0.9.9-preview.5" VERSION && bash install.sh
```

Pacman puede pedirte la contraseña y confirmación. Revisa la lista de paquetes antes de aceptar. El instalador verifica los archivos contra `SHA256SUMS`, comprueba el sistema, actualiza Arch completamente e instala las dependencias oficiales, prueba el perfil en una carpeta temporal, lo activa y arranca Hyprland. Las sumas detectan cambios respecto del manifiesto incluido en el repositorio. No autentican al autor.

Si ya tienes esta versión en `~/NoxArk-src` y se interrumpió la instalación, reanúdala sin volver a clonar.

```bash
cd ~/NoxArk-src && grep -Fxq "0.9.9-preview.5" VERSION && bash install.sh
```

## Volver a iniciar el escritorio

En cada reinicio entra en una TTY con tu cuenta normal y ejecuta lo siguiente.

```bash
~/.local/bin/noxarkctl desktop-start
```

El inicio por defecto sigue siendo manual. NoxArk no cambia tu gestor de inicio de sesión, el shell predeterminado ni las particiones. Opcionalmente puedes preparar SDDM con el tema NoxArk Obsidian y su sesión personalizada siguiendo [Greeter y locker](docs/greeter.md), sin activación automática. Consulta el plan con `~/.local/bin/noxarkctl desktop-plan`.

## Recorrido por el escritorio

| Atajo | Acción |
| --- | --- |
| **Super + Q** | Abrir Kitty con Zsh y ejecutar Fastfetch en cada nueva terminal |
| **Super + E** | Abrir Yazi, el explorador de archivos de NoxArk |
| **Super + F** | Abrir Firefox |
| **Super + C** | Cerrar la ventana activa |
| **Super + A** | Buscar aplicaciones con Wofi |
| **Super + W** | Recorrer los cinco fondos de escritorio |
| **Super + M** | NoxArk Maintenance |
| Super + P | Ocultar/mostrar IP en Waybar |
| Super + L | Bloquear con Hyprlock |
| Super + N | Abrir Neovim |
| Print | Capturar región y anotar |
| Super + Print | Captura completa y editor |
| Super + Mayús + R | Abrir OBS Studio (no graba al abrir) |
| Super + 1…5 | Cambiar de espacio de trabajo |
| Super + Mayús + 1…5 | Mover la ventana a otro espacio |
| Super + V | Alternar modo flotante |
| Super + X | Abrir el menú de sesión |

Super corresponde a la tecla de Windows. El dock se oculta cuando hay ventanas y reaparece al acercar el puntero al centro del borde inferior.

<details>
<summary>Ver la maqueta de Fastfetch</summary>

![Fastfetch en Kitty](referencias/NoxArk_Fastfetch.png)

</details>

Las imágenes son referencias de diseño. Queda pendiente la validación gráfica de esta entrega en hardware físico.

## Fondos de escritorio

**Super + W** cambia el fondo de todos los monitores. Cada pulsación avanza una posición. Después de Raven Eclipse se vuelve a Obsidiana. El último elegido se guarda en `~/.local/state/noxark/wallpaper` o bajo `$XDG_STATE_HOME`. El cambio también se puede ejecutar con `nx-ui wallpaper-toggle` desde Kitty. El selector utiliza el swaybg incluido y conserva el fondo activo si el nuevo proceso falla al arrancar.

| 1 · Obsidiana | 2 · Nox-chan | 3 · Midnight Code | 4 · Neon Skyline | 5 · Raven Eclipse |
|---|---|---|---|---|
| ![Obsidiana](assets/wallpaper.png) | ![Nox-chan](assets/wallpaper-noxchan.png) | ![Midnight Code](assets/wallpaper-midnight.png) | ![Neon Skyline](assets/wallpaper-skyline.png) | ![Raven Eclipse](assets/wallpaper-eclipse.png) |

## Privacidad y touchpad

Super + P o el icono de ojo en Waybar oculta/muestra las IP; el interruptor no altera la conexión o los permisos. El touchpad usa desplazamiento natural y gesto horizontal de tres dedos para cambiar entre escritorios. Se retiran los perfiles de actividad. Conserva notas, evidencias y configuraciones previas para rollback.

## Yazi y la terminal

El dock y los accesos del perfil en Wofi usan los mismos lanzadores que el teclado. Fastfetch aparece al iniciar una terminal interactiva de NoxArk. En ventanas pequeñas conserva el informe sin logo. Yazi y Neovim abren directamente en Kitty.

El instalador añade todas las dependencias opcionales de [Yazi en Arch](https://archlinux.org/packages/extra/x86_64/yazi/), con previsualizaciones de PDF, JSON, SVG, imágenes, videos y comprimidos. Incluye búsqueda con fd y ripgrep, navegación con fzf y zoxide, portapapeles y fuentes Nerd Font.

Durante la instalación se descarga [la colección oficial de plugins](https://github.com/yazi-rs/plugins) con Git desde la revisión exacta de packages/yazi-plugins.rev, incluida en SHA256SUMS, y se verifica que HEAD coincida. La revisión fue elegida para evaluar la versión Yazi 26.9.1 de Arch; no es una prueba de compatibilidad en ejecución. El perfil enlaza los plugins para Linux y omite mactag, exclusivo de macOS. La revisión queda registrada en $NOXARK_HOME/plugins.rev. Si falla la descarga, no se activa el perfil nuevo.

En Yazi pulsa la coma y después la letra indicada.

| Teclas | Acción | Teclas | Acción |
| --- | --- | --- | --- |
| `, c` | Comprimir | `, m` | Gestionar unidades |
| `, g` | Ver cambios de Git | `, f` | Filtrar |
| `, x` | Cambiar permisos | `, p` | Pegado inteligente |
| `, d` | Comparar archivos | `q` | Salir de Yazi |

Los demás plugins quedan disponibles para configurar. Rclone requiere cuentas configuradas por el usuario. Para revisar el entorno ejecuta `yazi --debug` en Kitty. Las preferencias de aplicaciones del usuario pueden prevalecer sobre la asociación de carpetas de la sesión.

## Ajustes y recuperación

- El perfil se guarda en `~/.local/share/noxark/` o en `$XDG_DATA_HOME/noxark/` si se definió esa variable.
- Para usar teclado latinoamericano añade `hl.config({input={kb_layout="latam",kb_variant=""}})` al archivo `local.lua` en la raíz del perfil, junto al enlace `current`.
- Tras dos instalaciones puedes volver al perfil anterior con `~/.local/bin/noxarkctl desktop-restore`. Se conserva el directorio sustituido. Los paquetes permanecen instalados.
- Si la pantalla queda negra, cambia a otra consola con Ctrl + Alt + F3. Comprueba la aceleración gráfica y revisa el registro del siguiente arranque.

```bash
~/.local/bin/noxarkctl desktop-start 2> ~/noxark-arranque.log
```

Si el escritorio abre, revisa `hyprctl configerrors` y `hyprctl monitors` desde Kitty. Para informar un error, incluye la versión de NoxArk, el entorno físico o virtual y el mensaje obtenido, eliminando cualquier dato privado.

## Desarrollo

Los paquetes se enumeran en [desktop.candidates](packages/desktop.candidates). Las pruebas locales se ejecutan con `bash tests/check.sh`, `bash tests/desktop.sh` y `bash tests/shortcuts.sh`. Después de revisar cambios en los archivos del perfil, regenera el manifiesto con los archivos ya agregados a Git.

```bash
find . -type f ! -path "./.git/*" ! -name SHA256SUMS -printf "%P\0" | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
```

Iconos de [Lucide](assets/icons/LICENSE). El proyecto se distribuye bajo [AGPL-3.0](https://github.com/n8m4d/NoxArk/blob/main/LICENSE).

## Módulos opcionales (0.5 preview)

```bash
bash noxark.sh modules
bash noxark.sh module-plan defense
bash noxark.sh module-install defense
```

Los módulos `defense`, `productivity`, `training` y `privacy` son independientes de la sesión gráfica. Cada instalación requiere confirmación; realiza una actualización completa de Arch con pacman y registra el inventario anterior y posterior en un directorio privado de estado. No activa servicios, VPN, capturas, grupos privilegiados ni auditorías. Para análisis defensivo comienza con archivos PCAP y muestras benignas propios; no es necesario conceder privilegios de captura. No se desinstalan paquetes automáticamente. Las pruebas realizadas aquí simulan pacman; la integración real de cada paquete y el arranque físico permanecen pendientes.

Consulta [Módulos y pruebas](docs/modules.md).


## Actualización y retirada reversible
Desde la TTY, usando un paquete NoxArk verificado y Arch actualizado:

```bash
bash noxark.sh desktop-update --kb us-intl
bash noxark.sh rollback
bash noxark.sh desktop-deactivate
bash noxark.sh desktop-reactivate
```

Son opciones independientes, no una secuencia obligatoria. Para una versión con nuevas dependencias consulta el plan y ejecuta el instalador completo. El actualizador comprueba los SHA256 gestionados antes de cambiar el perfil; si modificaste un archivo gestionado, se detiene sin reemplazarlo. Guarda personalizaciones en local.lua. El bloqueo evita operaciones simultáneas sobre el almacén. La desactivación retira solamente el enlace del perfil activo y conserva los despliegues, local.lua, preferencias y paquetes. Reactivar verifica los archivos antes de restaurar el enlace. No es una desinstalación del sistema ni un rollback de pacman, y no borra trozos de instalaciones fallidas para que puedas inspeccionarlos. Las operaciones no modifican particiones, bootloader, cuentas ni dotfiles originales.

Consulta [recuperación](docs/recovery.md).

### Integración en Arch
La fase 0.7 comprobó con pacman real en un bootstrap oficial firmado que el escritorio y los módulos resuelven dependencias. Consulta [el informe](docs/arch-validation.md). La instalación completa sigue pendiente: el entorno de prueba no permite inicializar el llavero de pacman. Se incluye un workflow de integración de GitHub para un contenedor desechable; todavía no está publicado ni ejecutado. No confundir resolución real de dependencias con instalación o validación gráfica.

## Herencia DarkArc y terminal Obsidian

Los inventarios Audit30 y Audit70 vuelven como módulos opcionales, con 100 herramientas originales de repositorios oficiales. Consulta o selecciona por suite/categoría con el gestor modular. Las herramientas sólo se instalan al confirmar; no se activa ningún servicio o herramienta de forma automática. [Inventario y validación](docs/darkarc.md).

Kitty conserva renderizado nativo con el tema Obsidian: negro azulado, cian de énfasis, pestañas violetas, tipografía Caskaydia Mono Nerd Font a 16 pt, prompt Zsh de dos líneas. La configuración gráfica real queda pendiente.

## Bluetooth, Mullvad, IP y terminal de emergencia
La versión 0.9 integra BlueZ, Blueman y Mullvad VPN desde Extra. Son servicios que se activan con una confirmación independiente durante la instalación o mediante connectivity-setup. Waybar muestra la IP local y el estado de la VPN, y un clic derecho comprueba la IP pública en el servicio de Mullvad. Se distingue la conexión local de la salida verificada; El interruptor Super+P oculta las direcciones. La comprobación periódica externa es opcional. En 0.9.8, Super+Shift+Q abre Kitty sin la configuración NoxArk; la TTY local es el rescate real. [Guía de conectividad](docs/connectivity.md).

## NoxArk Guard
Super+G abre un centro gráfico GTK con Timeshift, acceso a Btrfs Assistant opcional y espacios aislados por Bubblewrap. El usuario selecciona restauración o snapshots en la GUI correspondiente; no se cambian particiones ni se habilitan copias automáticas. Crea espacios privados, copia archivos elegidos y abre terminal sin red y sin HOME real, en modo lectura o escritura explícita. El aislamiento es limitado y no sustituye una VM para malware. [Guía y limitaciones](docs/guard.md).

## Hoja de ruta posterior a 1.0
Tras verificar la capa instalable de NoxArk, se plantea una ISO autónoma con Archiso y Calamares. Se mantendrá como fase separada; requiere nuevas pruebas de disco, cifrado, arranque y recuperación. [Plan ISO](docs/roadmap-iso.md).

## NoxArk 0.9.4: entrada y bloqueo coordinados

Greeter SDDM Qt 6 opcional y Hyprlock con el diseño Raven Eclipse de Nox-chan. Ambos usan autenticación nativa; no se habilita inicio automático, no se cambia PAM ni se reemplaza un gestor de sesión existente. Consulta la [guía de instalación por etapas](docs/greeter.md). Los cinco fondos y el selector Super + W se conservan.

### 0.9.5: teclado US International y verificación previa

`--kb us-intl` usa XKB `us` + `intl` con teclas muertas para acentos. La selección se guarda en el perfil y funciona tanto desde TTY como al elegir NoxArk en SDDM. Tras instalar el perfil, `bash noxark.sh desktop-verify` verifica sus archivos y pide al Hyprland instalado analizar la configuración sin iniciar un escritorio. No valida GPU, autenticación ni bloqueo real. El teclado de SDDM y la consola se administran por separado; consulta [Teclado](docs/keyboard.md).

### 0.9.6: NoxArk Keyboard

Abre Wofi con **Super + A** y busca **NoxArk Keyboard**. El selector GTK3 permite elegir US International, US estándar, Latam o España y aplicar/guardar el cambio sin reiniciar Hyprland. Se guarda por perfil, sin editar archivos gestionados ni teclado global. El campo de prueba no registra texto y no debe usarse para contraseñas. Consulta [teclado](docs/keyboard.md). La selección live y el formulario se prueban con compositor simulado; la comprobación real en metal queda pendiente.

### 0.9.6-preview.2 · Neon Skyline

Se corrigió el brazo duplicado de Nox-chan en Neon Skyline (1920 × 1080). Conserva su lugar como cuarto fondo con Super + W. Para actualizar el perfil activo, desde esta carpeta y con conexión a GitHub, ejecuta como usuario normal:

```bash
sha256sum -c --quiet --strict SHA256SUMS && bash noxark.sh desktop-update
```

Guarda tu trabajo, cierra sesión y vuelve a entrar en NoxArk. El perfil anterior queda disponible con `bash noxark.sh rollback` hasta la siguiente actualización. El comando de actualización descarga los complementos de Yazi y conserva tu elección de teclado.

### 0.9.7-preview.1 · NoxArk Keyboard

Desde Super + A, busca **NoxArk Keyboard**. Las tarjetas permiten comparar cuatro distribuciones. **Mayús** cambia la leyenda del mapa. Las teclas violetas combinan acentos. El campo de prueba usa la distribución activa, indicada arriba. Pulsa **Aplicar y guardar** para cambiar el perfil. Esc cierra la ventana.

Actualiza desde la carpeta de esta versión con conexión a GitHub, sin sudo. Conserva tu elección actual y vuelve a entrar en NoxArk para usar la nueva interfaz.

```bash
sha256sum -c --quiet --strict SHA256SUMS && bash noxark.sh desktop-update
```

### 0.9.7-preview.2 · Corrección de NoxArk Keyboard

Las tarjetas y Mayús permiten explorar los mapas aunque falle la verificación. El botón Reintentar vuelve a consultar la sesión. Aplicar y guardar requiere un mapa compatible. Se interpreta el marcador literal `[[EMPTY]]` como valor vacío en `kb_file` y `kb_variant`. Los archivos XKB personalizados se conservan.


### 0.9.8-preview.2 · Obsidian Legible

- **Kitty** único terminal incluido, CaskaydiaMono Nerd Font Mono SemiBold 16 pt, Bold para énfasis.  Neovim permanece en Super+N; Code - OSS aparece en Wofi y dock con colores Obsidian, preferencias propias, Workspace Trust y sin extensiones descargadas automáticamente.
- Tipografía coordinada Caskaydia en Waybar, Wofi, Mako, GTK gestionado, Keyboard, Guard y diseños de greeter/locker; 14–16 px en controles, tamaños adaptados para no saturar 1366×768. Las aplicaciones ajenas conservan sus preferencias.
- **Network**: NetworkManager y editor gráfico; icono de red Waybar clic abre editor, clic derecho solicita applet si NM ya está activo, sin migración ni activación automática. 
- **Firewall**: firewalld y firewall-config; desde Super+A → NoxArk Firewall; si está inactivo, solicita confirmación en Kitty. También admite `~/.local/bin/noxarkctl firewall-setup` solo después de revisar conectividad. No se configura ni reemplaza otro firewall.
- **Snapshots**: Snapper + Btrfs Assistant y Timeshift instalados; busca NoxArk Snapshots en Wofi. Si Btrfs raíz, abre Btrfs Assistant; en otros sistemas abre Timeshift. Guard mantiene ambas opciones, no configura snapshots. Restic opcional `module-install backup` para copias independientes cifradas.
- **Mantenimiento**: fwupd y smartmontools presentes, sin actualizaciones de firmware, tests de disco ni cambios automáticos. Foot no se incluye en instalaciones nuevas; en actualizaciones no se desinstala el paquete existente para proteger posibles configuraciones ajenas y el rollback.

**Actualización con paquetes nuevos:** desde el ZIP exacto o GitHub si ya subiste la versión, guarda tu trabajo, cierra sesión y entra a una TTY local. Ejecuta como usuario normal:

```bash
sha256sum -c --quiet --strict SHA256SUMS
bash noxark.sh desktop-deps
bash noxark.sh desktop-update
bash noxark.sh desktop-verify
bash noxark.sh desktop-start
```

No basta `desktop-update`, porque actualiza el perfil y no instala dependencias nuevas. Revisa el diálogo de pacman y cancela si aparecen conflictos inesperados. `desktop-restore`/rollback restaura el perfil, no revierte paquetes instalados. Lee [Obsidian Legible](docs/obsidian.md).

## Instalación autónoma (0.9.8-preview.2)

El repositorio descargado se utiliza para instalar o incorporar una versión nueva. Después, el escritorio, los plugins y un controlador verificado quedan en la instalación privada de NoxArk. No hace falta conservar el checkout para iniciar, verificar, restaurar, reactivar, administrar servicios ni instalar módulos. Las actualizaciones de **versión** se hacen desde un ZIP o checkout nuevo y verificado; el controlador instalado también admite reinstalar su propia versión.

Consulta [Instalación sin repositorio y prueba de eliminación](docs/standalone.md) antes de retirar la carpeta. No se elimina automáticamente, ni se mueve evidencia o notas existentes. El acceso al firewall es **Super+A → NoxArk Firewall**; si está inactivo, Kitty pide consentimiento y autenticación local antes de abrir firewall-config.

## NoxArk Maintenance · 0.9.9 Preview.1
Abre el centro con **Super + M**, desde **Super + A → NoxArk Maintenance** o desde el indicador de Waybar. Super+P alterna la privacidad de IP. Consulta [política y pruebas de mantenimiento](docs/maintenance.md). Todos los cambios del sistema son interactivos; solo las consultas se pueden automatizar voluntariamente. No se instala ni cambia ningún kernel, firmware, servicio, partición o snapshot por la mera apertura del centro.

### Preview.2 · Autenticación gráfica
NoxArk importa la sesión local verificada de logind (incluido XDG_SESSION_ID) y prepara hyprpolkitagent al iniciar y antes de abrir Snapshots. Conserva el modelo de permisos de Btrfs Assistant 3.x. Si Unlock no muestra solicitud de contraseña, abre Maintenance → Seguridad → Diagnóstico de autenticación. No se cambia ninguna regla Polkit ni se ejecuta la GUI como root. [Diagnóstico y pruebas](docs/authentication.md).

### Preview.3 · Creative Tools y Toolkits
Tema GTK3/GTK4 y paleta Qt5/Qt6 Obsidian, notas Obsidian/CherryTree, capturas Grim/Slurp/Swappy y grabación local mediante OBS Studio. **Super+A → NoxArk Toolkits** muestra inventario y permite la instalación voluntaria de Audit30/Audit70. Consulta [Apariencia, utilidades y perfiles](docs/creative-tools.md).

### Preview.5 · Virtualization
Wofi → NoxArk Virtualization: diagnóstico, instalación de VirtualBox oficial con DKMS y headers automáticos según kernels instalados, ISO Guest Additions y USB opcional. VMware queda deliberadamente excluido por compatibilidad con Arch rolling. No AUR, no ajustes de kernel/firmware automáticos. [Guía de virtualización](docs/virtualization.md).
