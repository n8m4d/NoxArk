# NoxArk Guard — instantáneas y espacios aislados

Abre Guard con **Super+G** o desde el menú de aplicaciones. La interfaz GTK ofrece dos entradas de recuperación y administración de espacios aislados. No modifica automáticamente el sistema de archivos, la tabla de particiones, el arranque, los servicios de snapshots ni la programación de copias.

## Instantáneas locales con GUI
Timeshift está en los repositorios oficiales de Arch y se instala con la base. Su asistente permite seleccionar una ubicación de snapshots, modo rsync o Btrfs y frecuencia. Si la raíz es ext4, utiliza rsync; si es Btrfs con subvolúmenes compatibles (@, @home), evalúa Btrfs. No conviertas el sistema, reparticiones ni cambies el layout para satisfacer el instalador. Revisa el espacio y verifica la recuperación antes de usarlo como base del trabajo. No hay snapshots configurados por defecto, evita configurar una frecuencia sin revisar el almacenamiento.

Btrfs Assistant + Snapper se incluyen en la base desde 0.9.8 y son la opción principal para instalaciones Btrfs existentes. recovery-btrfs sigue disponible como módulo de compatibilidad. NoxArk Snapshots desde Wofi abre Btrfs Assistant en Btrfs, y Timeshift en los demás sistemas. No uses dos gestores para los mismos subvolúmenes sin una estrategia clara. El botón de Guard indica si falta el programa. Timeshift normalmente protege el sistema, no documentos y evidencias personales; conserva copias cifradas en otro almacenamiento. Los snapshots locales no protegen contra pérdida del disco. Si /boot reside fuera del subvolumen, la restauración después de una actualización de kernel requiere un procedimiento específico. No restaures el equipo principal sin probar primero en una instalación no crítica.

Fuentes: https://github.com/linuxmint/timeshift, https://wiki.archlinux.org/title/Timeshift, https://wiki.archlinux.org/title/Snapper y https://archlinux.org/packages/extra/x86_64/btrfs-assistant/.

## Espacios aislados
Guard crea directorios privados 0700 bajo el directorio de datos de NoxArk, y permite copiar un archivo regular sin abrirlo, seleccionar un espacio y lanzar Kitty con un perfil Guard dedicado; el programa dentro del terminal se abre mediante Bubblewrap. Por defecto /work es de solo lectura; la escritura se autoriza por separado. No se comparten HOME real, red, sockets Wayland/D-Bus, /run del host ni /etc real; se monta /usr en solo lectura, /proc y /dev nuevos, se eliminan capacidades, se limita el tmpfs, se deshabilitan namespaces de usuario adicionales y se usan namespaces explícitos de usuario y red. Se rechazan enlaces, hardlinks, archivos especiales y submontajes dentro del espacio. Si bubblewrap no logra establecer el entorno, no se ejecuta la shell sin aislamiento.

El aislamiento se aplica solo al proceso abierto desde Guard: el directorio no se convierte por sí solo en una barrera; no abras muestras sospechosas en el explorador normal. La shell de análisis comparte kernel y binarios del host; no es una VM, no es una barrera evaluada independientemente y no se debe usar para ejecutar malware real ni muestras activas. El sistema anfitrión puede acceder a los archivos deliberadamente copiados; el espacio no está cifrado por sí mismo. Usa máquinas virtuales desechables y aisladas para código de alto riesgo.

Pruebas: se verificaron nombres y permisos, archivo regular, rechazo de sobrescritura, enlaces/hardlinks y argumentos del aislamiento. En el entorno cloud, Bubblewrap abortó antes del proceso con el error de permisos de socket NETLINK_ROUTE al crear la red aislada. No se relajaron las restricciones. La prueba real en Arch/GUI y la creación/restauración de instantáneas permanecen pendientes.

Referencia: https://github.com/containers/bubblewrap/blob/main/README.md.


En 0.9.8 Kitty es el emulador anfitrión, no se monta su socket dentro del entorno. El wrapper `nx-guard-run` deja visible un mensaje en caso de error, espera Intro y termina; no usa `kitty --hold` porque abriría una shell anfitriona al terminar. No se permite clonación ni remote control en el perfil Guard. La GUI no modifica discos, no activa programación ni ejecuta firmware. No abrir malware. Para evidencia de clientes, usa copia independiente cifrada verificada, por ejemplo Restic con `module-install backup`, fuera del disco de snapshots.
