# Módulos 0.5.0-preview.1

El catálogo registra origen, nombre y función. El 29 de diciembre de 2026 se consultó el catálogo público de Arch para los paquetes de defensa, privacidad, productividad y capacitación. En la máquina de destino `module-plan` vuelve a comprobar el repositorio configurado (core/extra); no utiliza AUR.

| Módulo | Prueba de aceptación local, no realizada todavía |
|---|---|
| defense | Abrir un PCAP sintético sin captura en vivo; probar una regla YARA sobre texto inocuo; consultar versión de Lynis. Reservar auditoría al equipo propio y bajo alcance. |
| productivity | Crear y abrir un informe de prueba en LibreOffice. |
| training | Grabar veinte minutos y comprobar audio, ventana elegida y reproducción. |
| privacy | Abrir una base local ficticia de KeePassXC y cifrar/descifrar un archivo sintético con age. No introducir datos reales en pruebas. |

No se habilitan unidades systemd mediante NoxArk, no se hace captura, escaneo, auditoría ni conexión automática. Pacman puede ejecutar los hooks normales de los paquetes. Antes de confirmar, haz una copia de seguridad y comprueba disco, hora y conexión. Si hay error, revisa los mensajes; nunca borres automáticamente el bloqueo de pacman.

Referencias: https://archlinux.org/packages/ y https://wiki.archlinux.org/title/System_maintenance
