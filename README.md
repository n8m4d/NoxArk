# NoxArk
Capa de personalización para arch linux, enfocada para ciberseguridad

# NoxArk

**Arch Linux · Hyprland · Desktop Preview 0.2.0**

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
| Super + Enter | Abrir Kitty con Zsh |
| Super + F | Mostrar Fastfetch con el logo de NoxArk |
| Super + N / Super + E | Abrir Neovim o Thunar |
| Super + B / Super + R | Abrir Firefox o el lanzador Wofi |
| Super + 1…5 | Cambiar de espacio de trabajo |
| Super + Mayús + 1…5 | Mover la ventana a otro espacio |
| Super + V / Super + Q | Alternar modo flotante o cerrar la ventana |
| Super + X | Abrir el menú de sesión |

Super corresponde a la tecla de Windows. El dock se oculta cuando hay ventanas y reaparece al acercar el puntero al centro del borde inferior.

<details>
<summary>Ver las maquetas de ventanas y Fastfetch</summary>

![Neovim, Thunar y Kitty](referencias/NoxArk_Ventanas.png)
![Fastfetch en Kitty](referencias/NoxArk_Fastfetch.png)

</details>

Las imágenes son referencias de diseño. El primer arranque gráfico en Arch y la compatibilidad con VirtualBox siguen pendientes de validación.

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

Los paquetes se enumeran en [desktop.candidates](packages/desktop.candidates). Las pruebas locales se ejecutan con `bash tests/check.sh` y `bash tests/desktop.sh`. Después de revisar cambios en los archivos del perfil, regenera el manifiesto con los archivos ya agregados a Git.

```bash
git ls-files -z assets bin config lib packages profiles tests noxark.sh VERSION | xargs -0 sha256sum > SHA256SUMS
```

Iconos de [Lucide](assets/icons/LICENSE). El proyecto se distribuye bajo [AGPL-3.0](https://github.com/n8m4d/NoxArk/blob/main/LICENSE).
