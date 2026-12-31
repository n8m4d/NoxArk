# NoxArk — siguiente etapa: ISO autónoma y Calamares

La primera versión estable 1.0 seguirá siendo una capa de configuración y herramientas sobre Arch Linux ya instalado. No incluye ISO y no toca particionado ni bootloader. El objetivo posterior, solicitado por Raphael, es transformar esa base en una distribución instalable desde medio live con Calamares.

## Propuesta después de validar 1.0
1. Crear perfil Archiso x86_64 reproducible a partir de releng, reutilizando manifiestos de paquetes y el branding NoxArk. Separar usuario live del usuario instalado, credenciales vacías y ningún secreto.
2. Empaquetar el configurador NoxArk e investigar una construcción propia reproducible de Calamares desde su upstream, con revisión de dependencias, licencia y firma. Archiso sí está en Extra. Calamares no figuraba por ese nombre en los índices core/extra consultados el 29-12-2026. No instalar AUR ni añadir una fuente sin evaluar y acordar el cambio de política.
3. Integrar módulos Calamares para idioma, teclado, zona horaria, creación de usuario, selección de disco, particionado y bootloader. Configurar explícitamente qué se escribe; nunca elegir ni borrar discos de forma automática. Diseñar opciones ext4/Btrfs y cifrado LUKS con recuperación comprobada. Separar edición base y suites de auditoría opcionales.
4. Construir ISO en un entorno desechable autorizado, verificar checksum y firma; pruebas UEFI/BIOS, instalación offline/online según diseño, particionado manual, dual boot solamente después de pruebas dedicadas, reinicio, recuperación, actualización y seguridad.
5. Pruebas físicas con disco de ensayo y reporte de aceptación antes de publicar. Documentar imagen live, instalación y recuperación. La primera versión no se compromete a fecha ni compatibilidad universal; no se ha iniciado la compilación.

Fuentes: https://wiki.archlinux.org/title/Archiso y https://calamares.io/about/.

## Qué falta para la distribución final (estado de 0.9.8)

| Hito | Estado | Criterio para darlo por terminado |
|---|---|---|
| Escritorio y funciones | Implementado en preview | Paquetes, perfiles, Nox-chan, terminal, VPN, Bluetooth, snapshots y herramientas mantienen sus pruebas. |
| Validación Arc/metal 1.0 | Pendiente | Instalación completa en Arch, verificación Hyprland real, dos sesiones, hardware y recuperación; pruebas de locker, VPN, aislamiento y teclado US Intl. |
| Empaquetado | Pendiente | Paquetes NoxArk versionados y firmados, manifiestos de repositorios oficiales, licencias, revisión de scripts de instalación y actualización. |
| ISO live | Pendiente | Archiso reproducible y arrancable desde USB, entorno live sin secretos, comprobación de checksum y funcionamiento básico sin tocar discos. |
| Calamares | Pendiente | Selección de teclado (US Intl), idioma, usuarios, disco, ext4/Btrfs/LUKS, bootloader; decisiones destructivas explícitas. Reproducir build propio y evaluar origen de paquetes. |
| Pruebas ISO | Pendiente | Instalación en discos virtuales desechables, luego SSD de ensayo, UEFI y BIOS si se decide soportarlo; reinstalación, arranque y rescate. |
| Publicación y mantenimiento | Pendiente | Hash/firma, release documentada, proceso de actualizaciones y regresiones de Arch rolling, canal de reporte de errores y seguridad. |

La ISO se desarrolla después de cerrar la base estable. La capa 1.0 y la ISO final son entregables distintos; no se trata de cambiar sólo el instalador. No hay aún ISO compilada ni fecha garantizada.

0.9.8 integra Code - OSS, Caskaydia, GUI de red/firewall/snapshots y mantenimiento. Antes de construir la ISO Alpha, validar estas funciones en metal y congelar 1.0 RC. La ISO deberá configurar NetworkManager, firmware y kernel LTS de respaldo de forma explícita, no replicar automáticamente servicios personales ni copias de evidencia.
