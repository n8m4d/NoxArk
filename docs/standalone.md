# NoxArk independiente del checkout

Actualiza desde la carpeta de la nueva versión en una TTY local, como usuario normal:

```bash
sha256sum -c --quiet --strict SHA256SUMS
bash noxark.sh desktop-deps && bash noxark.sh desktop-update
~/.local/bin/noxarkctl --version
~/.local/bin/noxarkctl desktop-verify
```

La instalación usa `$XDG_DATA_HOME/noxark` (por defecto `~/.local/share/noxark`). El perfil activo y anterior son despliegues versionados con archivos propios; los enlaces de los plugins apuntan a una copia de Yazi dentro del despliegue. El controlador conserva una copia de los archivos verificados de la versión, sin .git ni archivos personales sin seguimiento. Su referencia es independiente del perfil, por lo que el comando sigue funcionando con un rollback anterior a 0.9.8-preview.2 o con el perfil desactivado. No se modifican los dotfiles globales.

El ejecutable se instala en el almacén y se crea un enlace en `~/.local/bin/noxarkctl` si está libre. Si existe un comando ajeno, se conserva; usa directamente `"${XDG_DATA_HOME:-$HOME/.local/share}/noxark/noxarkctl"`. Si ~/.local/bin está en PATH, basta con noxarkctl. El controlador comprueba el manifiesto antes de ejecutar; no es una firma del autor.

## Retirar la carpeta original sin perder trabajo

1. Sal del escritorio, abre una TTY y ejecuta `cd ~`.
2. Comprueba que el controlador da la versión esperada y verifica la configuración.
3. Revisa dentro de ~/NoxArk: las versiones anteriores podían guardar allí Notas.md y Evidencias. Conserva esos archivos y cualquier trabajo local; no mezcles pruebas de clientes con el código. La versión nueva abre notas y evidencias en el directorio de documentos de XDG (normalmente ~/Documents/NoxArk), nunca en el checkout predeterminado. Si ya hay archivos en el destino, no los sobrescribas.
4. Renombra temporalmente la carpeta del checkout (por ejemplo ~/NoxArk → ~/NoxArk-respaldo-fuente), no el almacén de instalación.
5. Ejecuta `~/.local/bin/noxarkctl desktop-start` desde HOME. Prueba Super+A, Kitty, Yazi, Code OSS, los fondos, teclado, firewall y snapshots. Si usas SDDM, prueba un nuevo inicio de sesión también. Solo cuando estés satisfecho y hayas respaldado tus datos, elimina tú mismo la carpeta renombrada.

## Administración sin repositorio

```bash
~/.local/bin/noxarkctl doctor
~/.local/bin/noxarkctl desktop-verify
~/.local/bin/noxarkctl modules
~/.local/bin/noxarkctl module-install defense
~/.local/bin/noxarkctl firewall-setup
~/.local/bin/noxarkctl maintenance-status
~/.local/bin/noxarkctl maintenance-check
~/.local/bin/noxarkctl maintenance-update
~/.local/bin/noxarkctl rollback
~/.local/bin/noxarkctl desktop-deactivate
~/.local/bin/noxarkctl desktop-reactivate
```

Estos comandos son ejemplos independientes, no una secuencia. El rollback restaura el perfil, no paquetes o datos. El módulo y la activación de servicios requieren confirmación. El controlador instalado puede reinstalar su propia versión con `desktop-update --kb us-intl`; si necesita descargar plugins, requiere red. Para introducir una versión nueva, descarga y verifica una nueva fuente, actualiza dependencias y ejecuta desktop-update desde ella. Si el controlador se daña, recupera con un ZIP de confianza. El instalador opcional de SDDM copia archivos estáticos al sistema y no depende del checkout, aunque su actualización sigue siendo explícita.

## Firewall

Super+A abre Wofi; busca **NoxArk Firewall** o cortafuegos. Con firewalld activo abre firewall-config directamente. Si está inactivo, abre Kitty, explica el impacto y solicita confirmación y sudo. Cancelar no activa servicios. Si hay otro firewall conocido o SSH, se detiene. No se reemplazan reglas ni se modifica otro firewall. Comprueba las zonas, Mullvad y conectividad de laboratorio. No se detectan todas las reglas manuales existentes.

La prueba automatizada renombra la copia de origen, arranca Hyprland simulado desde una carpeta distinta y verifica mantenimiento, módulos, rollback y desactivación/reactivación. Se comprobó también la migración de 0.9.8-preview.1 a 0.9.8-preview.2 con el paquete original. Si vuelves a una versión anterior, sus acciones de notas/evidencias conservan el comportamiento histórico; evita usarlas hasta regresar a la versión nueva. No sustituye el ensayo físico de Wofi, SDDM, Firewalld o GPU.
