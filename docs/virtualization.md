# NoxArk Virtualization · 0.9.9-preview.5

## Estado y decisión de estabilidad
VirtualBox 7.2.24-1, sus módulos DKMS y Guest Additions ISO están en Extra (catálogo oficial comprobado). VMware Workstation Pro es gratuito incluso para uso comercial y educativo, pero no está en Core/Extra y Arch no figura en los hosts oficialmente soportados consultados. La distribución rolling puede romper los módulos vmmon/vmnet al actualizar el kernel; el instalador externo agrega archivos y servicios fuera de pacman. **Se excluye deliberadamente VMware de NoxArk**, sin bundle, dependencias, comandos o lanzadores propios. No se elimina un VMware que el usuario ya tuviera instalado. No se modifica AUR, arranque, firmware, Secure Boot o configuración KVM.

Abre Wofi (Super+A) → **NoxArk Virtualization**. Diagnóstico y VirtualBox muestran el estado sin instalar o iniciar nada. Comprueba AMD-V/SVM o Intel VT-x en UEFI, RAM y almacenamiento libre. Guarda trabajo, respalda VM apagadas y comprueba recuperación antes de actualizar. No ejecutes distintos hipervisores simultáneamente. KVM puede reservar virtualización en kernels recientes; no se descargan ni bloquean módulos ni se cambian parámetros de arranque automáticamente.

## VirtualBox
1. Consultar plan y pulsar **Instalar VirtualBox y dependencias**. Se instalarán virtualbox, virtualbox-host-dkms, virtualbox-guest-iso, dkms, base-devel, más headers de los kernels oficiales detectados: linux, linux-lts, linux-zen, linux-hardened. No se instalarán otros kernels. La actualización es íntegra (pacman -Syu --needed) y se confirma en Kitty; los hooks oficiales DKMS reconstruyen módulos con los cambios de kernel.
2. Reinicia tras la actualización. Diagnóstico debe mostrar vboxdrv, vboxnetflt, vboxnetadp presentes; el driver principal necesita estar cargado. Confirma versión con VBoxManage --version y prueba una VM descartable. Si DKMS falla, revisa dkms status; si Secure Boot rechaza el módulo, utiliza una estrategia de firma apropiada, no desactives Secure Boot por defecto.
3. Acceso USB opcional: botón **Habilitar acceso USB** solicita confirmar añadir únicamente tu cuenta a vboxusers. Sal y vuelve a entrar. No se requieren cambios de grupos para VM básica. No se activa vboxweb ni se instala Extension Pack propietario (licencia separada). Guest Additions ISO se monta e instala desde el invitado.

CLI alternativo:

    ~/.local/bin/noxarkctl module-plan virtualization-vbox
    ~/.local/bin/noxarkctl module-install virtualization-vbox
    ~/.local/bin/noxarkctl virtualization-status

El centro comprueba disponibilidad de headers/módulos del kernel activo y bloquea las transacciones de instalación/mantenimiento al detectar máquinas virtuales comunes en ejecución. No elimina VM, redes, servicios ni configura puentes automáticamente.

## Laboratorio
Usa NAT para descargar inicialmente cuando sea apropiado y red interna aislada entre invitados para ejercicios. Host-only permite llegar al host: no equivale a aislamiento del host. No uses bridge por defecto ni carpetas compartidas, portapapeles, USB o arrastre con material no confiable. Reserva memoria al host y empieza con 2–4 vCPU y 4–8 GiB por VM según carga. No se ha comprobado ese hardware ni garantía de rendimiento.

## Aceptación física
Confirmar VT-x/AMD-V, headers, módulos tras reboot; abrir VirtualBox, arrancar/apagar una VM conocida no sensible, comprobar gráficos, NAT y red aislada, almacenamiento, Guest Additions, suspensión y después de actualización del kernel. Verificar Mullvad y firewalld antes/después. No se ha realizado instalación real, compilación de módulos ni arranque físico de VM desde el entorno de desarrollo.

Fuentes: [ArchWiki VirtualBox](https://wiki.archlinux.org/title/VirtualBox), [ArchWiki VMware](https://wiki.archlinux.org/title/VMware), [Broadcom hosts compatibles](https://community.broadcom.com/vmware-cloud-foundation/blogs/jahnin-rajamoni/2026/12/01/supported-host-operating-systems-for-workstation-player-16-x-17-x-25h2-26h1-and-vmware-workstation-pro-16-x-17-x-25h2-26h1), [VMware FAQ](https://www.vmware.com/docs/desktop-hypervisor-faqs), [Oracle VirtualBox](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Introduction.html).
