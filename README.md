# NoxArk
Capa de personalización para arch linux, enfocada para ciberseguridad

# NoxArk

**Arch Linux · Hyprland · Desktop Preview 0.2.1**

NoxArk convierte una instalación mínima de Arch Linux en un escritorio para trabajar en ciberseguridad. Integra un entorno gráfico en tonos cian y violeta, terminal, editor y explorador de archivos. La instalación conserva el arranque de Arch y guarda el perfil por separado.

![Maqueta del escritorio con Waybar y dock](referencias/NoxArk_Escritorio.png)

## Instalación rápida

Desde una **TTY local de Arch Linux x86_64 actualizado**, entra con un usuario normal con acceso a sudo. Necesitas systemd, conexión a internet y gráficos compatibles con Wayland. Si usas VirtualBox, activa VMSVGA y aceleración 3D y guarda una instantánea de Arch antes de comenzar.

Copia y pega esta línea completa. Descarga la rama principal de [n8m4d/NoxArk](https://github.com/n8m4d/NoxArk) en una carpeta nueva.

```bash
sudo pacman -S --needed git && git clone --depth 1 https://github.com/n8m4d/NoxArk.git ~/NoxArk-src && cd ~/NoxArk-src && bash install.sh
```

Pacman puede pedirte la contraseña y confirmación. Revisa la lista de paquetes antes de aceptar. El instalador verifica los archivos contra `SHA256SUMS`, comprueba el sistema, instala las dependencias oficiales, prueba el perfil en una carpeta temporal, lo activa y arranca Hyprland. Las sumas detectan cambios respecto del manifiesto incluido en el repositorio. No autentican al autor.

Si ya tienes esta versión en `~/NoxArk-src` y se interrumpió la instalación, reanúdala sin volver a clonar.

```bash
cd ~/NoxArk-src && bash install.sh
```

## Volver a iniciar el escritorio

En cada reinicio entra en una TTY con tu cuenta normal y ejecuta lo siguiente.

```bash
cd ~/NoxArk-src && bash noxark.sh desktop-start
```

El inicio es manual. NoxArk no cambia tu gestor de inicio de sesión, el shell predeterminado ni las particiones. Para revisar el plan sin instalar paquetes, ejecuta `bash noxark.sh desktop-plan` desde el proyecto.

## Recorrido por el escritorio

| Atajo | Acción |
| --- | --- |
| **Super + Q** | Abrir Kitty con Zsh y ejecutar Fastfetch en cada nueva terminal |
| **Super + E** | Abrir Yazi, el explorador de archivos de NoxArk |
| **Super + F** | Abrir Firefox |
| **Super + C** | Cerrar la ventana activa |
| **Super + A** | Buscar aplicaciones con Wofi |
| Super + N | Abrir Neovim |
| Super + 1…5 | Cambiar de espacio de trabajo |
| Super + Mayús + 1…5 | Mover la ventana a otro espacio |
| Super + V | Alternar modo flotante |
| Super + X | Abrir el menú de sesión |

Super corresponde a la tecla de Windows. El dock se oculta cuando hay ventanas y reaparece al acercar el puntero al centro del borde inferior.

<details>
<summary>Ver la maqueta de Fastfetch</summary>

![Fastfetch en Kitty](referencias/NoxArk_Fastfetch.png)

</details>

Las imágenes son referencias de diseño. El primer arranque gráfico en Arch y la compatibilidad con VirtualBox siguen pendientes de validación.

## Yazi y la terminal

El dock y los accesos del perfil en Wofi usan los mismos lanzadores que el teclado. Fastfetch aparece al iniciar una terminal interactiva de NoxArk. En ventanas pequeñas conserva el informe sin logo. Yazi y Neovim abren directamente en Kitty.

El instalador añade todas las dependencias opcionales de [Yazi en Arch](https://archlinux.org/packages/extra/x86_64/yazi/), con previsualizaciones de PDF, JSON, SVG, imágenes, videos y comprimidos. Incluye búsqueda con fd y ripgrep, navegación con fzf y zoxide, portapapeles y fuentes Nerd Font.

Durante la instalación se descarga [la colección oficial de plugins](https://github.com/yazi-rs/plugins) con Git. El perfil enlaza los plugins para Linux y omite mactag, exclusivo de macOS. La revisión descargada queda registrada en `$NOXARK_HOME/plugins.rev`. Los plugins externos no forman parte de SHA256SUMS. El perfil se activa después de comprobar los complementos asignados.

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
- Para usar teclado latinoamericano añade `hl.config({input={kb_layout="latam"}})` al archivo `local.lua` en la raíz del perfil, junto al enlace `current`.
- Tras dos instalaciones puedes volver al perfil anterior con `bash noxark.sh desktop-restore`. Los paquetes permanecen instalados.
- Si la pantalla queda negra, cambia a otra consola con Ctrl + Alt + F3. Comprueba la aceleración gráfica y revisa el registro del siguiente arranque.

```bash
cd ~/NoxArk-src && bash noxark.sh desktop-start 2> ~/noxark-arranque.log
```

Si el escritorio abre, revisa `hyprctl configerrors` y `hyprctl monitors` desde Kitty. Para informar un error, incluye la versión de NoxArk, el entorno físico o virtual y el mensaje obtenido, eliminando cualquier dato privado.

## Desarrollo

Los paquetes se enumeran en [desktop.candidates](packages/desktop.candidates). Las pruebas locales se ejecutan con `bash tests/check.sh`, `bash tests/desktop.sh` y `bash tests/shortcuts.sh`. Después de revisar cambios en los archivos del perfil, regenera el manifiesto con los archivos ya agregados a Git.

```bash
git ls-files -z assets bin config lib packages profiles tests noxark.sh VERSION | xargs -0 sha256sum > SHA256SUMS
```

Iconos de [Lucide](assets/icons/LICENSE). El proyecto se distribuye bajo [AGPL-3.0](https://github.com/n8m4d/NoxArk/blob/main/LICENSE).
