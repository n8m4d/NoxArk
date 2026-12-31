# NoxArk Maintenance · política de mantenimiento
**Estado: 0.9.9-preview.2.** GUI GTK3 en Obsidian (Caskaydia); Super+M, Wofi, Waybar. Super+Shift+M selecciona los perfiles y el clic en Waybar sigue funcionando.

## Política
| Frecuencia | Control |
|--|--|
| Diario | Consulta voluntaria de paquetes (checkupdates, base temporal), vulnerabilidades conocidas (arch-audit contra fuente oficial descargada) y noticias RSS de Arch. |
| Semanal | Actualización integral interactiva, con respaldo confirmado. Urgente cuando haya corrección relevante de seguridad, sin esperar a la ventana semanal. Evita actualizaciones antes de una actividad crítica. |
| Mensual | Comprobar espacio, SMART, firmware, servicios con fallo, archivos de configuración pendientes y copia independiente. |
| Antes/después | Revisar noticias, recuperación, espacio, inventarios y snapshots; comprobar Hyprland y servicios, reiniciar voluntariamente cuando corresponda. |

El interruptor de revisión diaria está desactivado de fábrica. Si lo habilitas, Waybar solicita una consulta cuando la última comprobación completa tiene más de 24 h (si falló, reintenta después de 2 h), mientras haya sesión abierta y fuera de Clase. No hay un servicio del sistema, timer persistente, descarga de paquetes ni instalación desatendida. Solo se consultan mirrors configurados, feed oficial de noticias y JSON del rastreador. arch-audit compara el catálogo con el inventario local; no envía una lista de tus paquetes. Error, falta de datos o resultado vencido se marcan como desconocido, no verde. Un resultado sin paquetes señalados no prueba ausencia de vulnerabilidades.

## Actualización interactiva
Abre Actualizaciones → Consultar y revisa noticias. Luego pulsa **Revisar e iniciar actualización completa**. Alternativa: `~/.local/bin/noxarkctl maintenance-update` en terminal local. No ejecuta desde SSH, redirigido ni en segundo plano. Comprueba bloqueo, espacio (mínimos conservadores: 3 GiB raíz y 128 MiB en cada montaje de arranque separado; no garantizan todos los tamaños), estado del perfil y sistema. Solicita confirmación de que comprobaste noticias, alimentación y recuperación externa.

Si raíz es Btrfs y la configuración Snapper root existente apunta a /, crea snapshot pre y post con sudo tras consentimiento. Si snap-pac ya está instalado, evita duplicar su mecanismo. Si Snapper no está configurado, no lo configura: pide respaldo/recuperación comprobada; con ext4, prepara Timeshift por GUI antes. Un fallo al crear el snapshot previo impide iniciar pacman. Se usa solo `sudo pacman -Syu` y su propio diálogo, no se modifican repositorios, no se fuerzan conflictos, ni se fusionan .pacnew/.pacsave. Tras la transacción se invalida la consulta previa, registra inventarios y estados, lista .pacnew y servicios fallidos, pide revisar la configuración Hyprland. No reinicia automáticamente. Si falla, conserva el registro y evita reiniciar precipitadamente; no lanza rollback ni intenta arreglar por fuerza.

El snapshot de raíz puede no abarcar /boot, EFI, home o subvolúmenes separados. Revisa una copia de arranque coherente y un medio live antes de actualizar. El kernel LTS alternativo debe integrarse y probarse cuando se conozca el gestor/particionado; este lanzamiento no cambia arranque ni instala kernels automáticamente. Snapshots no son backup; Restic/copia cifrada externa para evidencias de clientes. Retención de Snapper/Timeshift configurable por GUI: como punto de partida, conserva 3 pares de transacción recientes y ajusta con capacidad medida, nunca purga automáticamente el centro. Prueba restaurar a un entorno descartable.

## Estado y seguridad
Estado muestra espacio, filesystem, kernel, montaje /boot y servicios fallidos. Seguridad muestra paquetes señalados y estado de firewalld, NetworkManager, Bluetooth y daemon Mullvad. Estado del daemon no significa VPN verificada. Botones hacia Firewall, Mullvad, rastreador y noticias; no cambia reglas. Diagnóstico de autenticación permite verificar y reiniciar voluntariamente el agente gráfico de usuario (ver [Autenticación](authentication.md)). Recuperación abre Snapshots, salud SMART/firmware y registros privados. SMART solo opera si eliges explícitamente un disco enumerado, con `smartctl -H` (no ejecuta prueba de disco); firmware solo consulta `fwupdmgr get-updates` tras confirmación, no actualiza firmware. Los registros están en `$XDG_STATE_HOME/noxark/maintenance` (por defecto ~/.local/state/noxark/maintenance), con permisos privados, no se envían ni suben.

## Prueba física
1. Actualizar dependencias y perfil desde ZIP verificado; entrar después de cerrar sesión. Super+M, Super+Shift+M, Wofi y Waybar.
2. Consultar actualizaciones con red y después sin ella. El indicador nunca debe indicar limpio si alguna consulta falló. Probar interruptor diario y Clase.
3. Abrir GUI Snapshots y verificar layout real. Prueba primero creación/restauración en disco de ensayo y respaldo de /boot/EFI si separado.
4. Cancelar actualización en el primer diálogo; constatar que pacman no se ejecutó. Cuando respaldo y recuperación estén verificados, probar una actualización real desde una ventana de mantenimiento. Verificar registro, audio/red, bloqueo, arranque, paquetes, GUI y rollback del perfil.
5. No autorizar uso de datos de clientes hasta verificar cifrado, privacidad y recuperación.

Fuentes: [ArchWiki System maintenance](https://wiki.archlinux.org/title/System_maintenance), [checkupdates(8)](https://man.archlinux.org/man/extra/pacman-contrib/checkupdates.8.en), [arch-audit(1)](https://man.archlinux.org/man/extra/arch-audit/arch-audit.1.en), [Arch Security](https://security.archlinux.org/), [Snapper](https://wiki.archlinux.org/title/Snapper).
