# Teclado US International

En instalaciones nuevas NoxArk usa `us-intl`: layout XKB `us`, variante `intl` (US International con teclas muertas). Se conserva `latam`, `es` y `us` estándar. Para elegir explícitamente:

```bash
bash noxark.sh plan --kb us-intl
bash noxark.sh install --kb us-intl
```

El instalador inicia Hyprland al final. Si prefieres validar paso a paso, instala dependencias con `desktop-deps`, activa el perfil con `desktop-install --kb us-intl`, verifica con `desktop-verify` y abre con `desktop-start`. Para cambiar un perfil ya instalado, cierra sesión y usa `desktop-update --kb us-intl`. Sin `--kb` se mantiene la selección anterior; el rollback recupera también el teclado anterior. No se modifica la distribución global de consola, el arranque ni las contraseñas.

Prueba con texto ficticio antes de bloquear: `'` seguido de `e` → `é`; `~` seguido de `n` → `ñ`; `'` seguido de espacio → `'`. Se trata de US International con dead keys, no `altgr-intl` ni teclado latinoamericano. Comprueba especialmente símbolos de tus contraseñas sin escribirlas en texto visible.

## Greeter y consola

Hyprlock utiliza la distribución de la sesión Hyprland; el greeter SDDM que aparece antes de entrar puede tener otro teclado. Comprueba el estado de configuración del sistema con `localectl status` y `localectl list-x11-keymap-variants us`. No se cambia automáticamente. Si deseas configurar manualmente el valor global gráfico de SDDM (en su backend X11) y confirmaste que puedes recuperar el acceso por TTY, puedes usar `sudo localectl --no-convert set-x11-keymap us pc105 intl`. Esto afecta el teclado gráfico global; registra primero la configuración anterior y no lo ejecutes si quieres preservarla. `--no-convert` conserva el teclado de la consola; no cambia el teclado de descifrado temprano. Comprueba el resultado de SDDM, pues puede utilizar otra configuración. Hyprland utiliza su selección independiente.

Referencias: [Hyprland keyboard layouts](https://wiki.hypr.land/0.57.0/configuring/core/binds/keyboard-layouts/), [localectl](https://www.freedesktop.org/software/systemd/man/latest/localectl.html).

## Si ya preparaste el greeter de 0.9.4

La sesión instalada en `/usr/local/bin/noxark-session` de 0.9.4 no conoce aún el identificador `us-intl`. Si ya copiaste ese archivo con el instalador opcional, compara con tu copia original de 0.9.4 y, sólo si coincide y es la instalación NoxArk que quieres actualizar, sustituye únicamente ese launcher por `greeter/noxark-session` de 0.9.5 con permisos 0755 propiedad root. Conserva una copia anterior. Si no habías instalado SDDM/NoxArk, sigue `docs/greeter.md` normalmente; el nuevo launcher ya acepta la variante. No reinstales ni reinicies el gestor automáticamente.


## 0.9.6: selector gráfico NoxArk Keyboard

1. Pulsa **Super + A** para abrir Wofi (el atajo sigue abriendo Wofi, no el selector directamente).
2. Busca y abre **NoxArk Keyboard**.
3. Elige una de las cuatro distribuciones, pulsa **Aplicar y guardar**, y verifica el estado y símbolos en el campo de texto ficticio (no contraseñas).
4. Cerrar sin aplicar no cambia nada; después de aplicar puedes elegir de nuevo la anterior y guardar. No se reinicia la sesión ni se cambia el teclado de SDDM, consola o cifrado.

La GUI guarda una preferencia privada `keyboard.override` junto al archivo base `keyboard` de cada despliegue (fuera del manifiesto gestionado). En un reload o nuevo inicio de sesión, esa selección explícita prevalece solo sobre las dos opciones de teclado; `local.lua` conserva sus demás ajustes. Una actualización sin `--kb` toma la preferencia efectiva del perfil previo, y `desktop-update --kb <identificador>` permite elegir otra explícitamente. El rollback activa el archivo de preferencia de la versión anterior. Si el perfil cambia mientras el selector está abierto, se rechaza la modificación y se pide reiniciar sesión.

Se rechazan mapas globales múltiples o personalizados y archivos de preferencia inesperados. Si la comprobación del cambio o la escritura falla, se intenta restaurar el mapa previamente verificado y se informa. Si no se confirma la recuperación, cierra/reinicia la sesión antes de bloquear. En dispositivos con reglas de teclado individuales comprueba cada dispositivo físico: el selector sólo configura el mapa global de Hyprland, no modifica reglas personalizadas ni afirma que todos los teclados obedecen esa configuración. No guarda lo escrito en el campo de pruebas.

**Recuperación**: desde una TTY libre cierra la sesión y ejecuta desde el ZIP descomprimido `bash noxark.sh desktop-update --kb us-intl`; la selección explícita instala/reactiva una versión con ese teclado. Si quieres regresar a la versión anterior, `bash noxark.sh rollback`. Antes de bloquear verifica caracteres ficticios `é ñ @ ' ~ /`, el teclado del greeter y la contraseña real solo en su campo seguro.

**Prueba en metal:** en Wofi busca NoxArk Keyboard, comprueba que se abre una ventana independiente, cambia a otro mapa, prueba caracteres, vuelve a US Intl, cierra sesión y reingresa; verifica que el mapa permanezca y luego prueba Hyprlock. No marques la aceptación si un teclado físico o el locker no usa el mapa esperado.

Implementación: GTK3 ya incluido; `hyprctl eval` con valores permitidos y `getoption input.kb_layout/input.kb_variant` en JSON para verificar el cambio, según [Hyprland 0.57 CLI](https://wiki.hypr.land/0.57.0/configuring/core/advanced-configuration/using-hyprctl/) y [código oficial v0.57.2](https://github.com/hyprwm/Hyprland/blob/v0.57.2/src/ipc/s1/Commands.cpp). Tests simulan el compositor, usan archivos y bloqueo reales, verifican selección, rechazo, restauración tras fallo, privacidad y persistencia. El dispositivo físico y Hyprland runtime aún requieren aceptación.

## Interfaz de 0.9.7

La tarjeta seleccionada controla la vista previa. La insignia superior muestra el mapa en uso. Las cuatro filas representan las principales teclas alfanuméricas, con formas simplificadas y sin la tecla ISO adicional. **Mayús** alterna la leyenda de símbolos. Las teclas violetas son teclas muertas. El mapa es una referencia visual y no inyecta pulsaciones.

Al escribir en el campo de prueba, se iluminan las teclas de la distribución activa cuando coincide con la vista previa. El botón de borrado vacía el campo. No introduzcas datos confidenciales. Al cerrar con Esc se descarta cualquier selección pendiente. Las preferencias ya aplicadas se conservan.

Para probar la ventana desde una sesión gráfica con el gestor simulado, ejecuta `python -B tests/keyboard-gtk.py` desde el proyecto. La prueba no cambia la distribución real. La carga del CSS y las leyendas XKB se validaron por separado. Quedan pendientes la validación gráfica y la prueba del teclado físico en Hyprland.
