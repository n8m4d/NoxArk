# Validación real de resolución de paquetes — 2026-12-29

Se descargó el bootstrap x86_64 oficial de Arch 2026.12.01 (121 MiB). 
- SHA256 comprobado contra https://archlinux.org/iso/2026.12.01/sha256sums.txt: 9aae9261f3cbbbec396f73ca0173834f0f451e33679ad753f1a80a0dec7eeb0c.
- Firma OpenPGP válida con la huella publicada en https://archlinux.org/download/: 3E80CA1A8B89F69CBA57D98A76A5EF9054449A5C. La huella se contrastó con la página oficial y la clave pública se importó en un llavero de prueba separado.
- Se ejecutó pacman 7.1.0/libalpm 16.0.1 dentro de un chroot de ese bootstrap (raíz de un espacio de nombres de usuario, no root del anfitrión), usando los índices core y extra descargados de geo.mirror.pkgbuild.com. Con -Sup --needed --noconfirm --print-format sin instalar nada, pacman resolvió las dependencias y actualización completa:
  - Escritorio: 427 entradas, 656,747,497 bytes de transferencia potencial (0.61 GiB).
  - Escritorio y los cuatro módulos: 495 entradas, 1,035,659,638 bytes (0.96 GiB).
Los archivos TSV registran nombre, versión, tamaño. Son estimaciones de transferencia para ese bootstrap y fecha, no espacio instalado ni descarga efectiva.
Se intentó preparar el llavero para instalar paquetes; el entorno aislado denegó /dev/null. No se deshabilitó la firma ni se instaló ningún paquete en el anfitrión. La instalación real, los hooks, Wayland y la prueba de hardware quedan pendientes. No se considera aprobación para 1.0.

La versión 0.7 actualiza Arch como una transacción completa al instalar dependencias del escritorio. Conserva inventarios antes/después y verifica los paquetes solicitados, abortando antes de activar si pacman devuelve un error.

## Automatización propuesta de integración
Se incluye .github/workflows/arch-integration.yml y tests/arch-container.sh. El workflow usaría una imagen oficial de Arch fechada, instalaría los paquetes oficiales en un contenedor desechable y probaría comandos y configuración del perfil con usuario sin privilegios. Se ejecuta en GitHub Actions cuando los archivos se publiquen o se active manualmente. Aún no se ha publicado ni ejecutado en GitHub y no sustituye un arranque con systemd ni una sesión física con GPU.

## Ensayo de actualización real del perfil
Se extrajo el ZIP anterior 0.6.0-preview.1 en un directorio temporal. Se instaló su perfil con descarga real de la revisión fija de Yazi, se añadió local.lua y un archivo no relacionado de Hyprland, se actualizó a 0.7.0-preview.1, se verificó la integridad y se recuperó 0.6 mediante rollback. Ambas personalizaciones quedaron intactas. Esto valida la migración de los perfiles de usuario en Debian, no los paquetes, la sesión gráfica o el arranque Arch físico.

## 0.9.5 — prevalidación de teclado y arranque

Se cotejó `start-hyprland -- --config`, los dispatchers de foco, movimiento a workspace, mouse y opciones de entrada con documentación oficial Hyprland 0.57. Se ejecutó código Lua real en Lua 5.4 (Lupa 2.6 en directorio de pruebas) con API Hyprland simulada: cuatro distribuciones, variante predeterminada, atajos y llamada de servicios al arrancar. Se compiló XKB real mediante libxkbcommon del entorno de prueba y se comprobó que US International compone é, ñ y apóstrofo literal; US estándar devuelve apóstrofo sin tecla muerta. Se añadió `desktop-verify`, que comprueba integridad del perfil y ejecuta `hyprland --verify-config` con el teclado registrado en una instalación Arch; el despacho se probó con binario simulado y permanece pendiente su ejecución real en Arch. `desktop-start` ahora exige TTY local e integridad del despliegue, y verifica dependencias indispensables de bloqueo/terminal de emergencia. No se ha ejecutado Hyprland físico ni se ha cambiado el teclado global.

Migración real de perfiles con descarga de la revisión fija de Yazi: 0.9.4 con `latam` → 0.9.5 conservando `latam` sin opción → rollback → 0.9.5 con `us-intl` explícito → rollback que recuperó `latam`. Todos los manifiestos verificados. No se instalaron paquetes del sistema.
