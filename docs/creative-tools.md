# NoxArk 0.9.9-preview.3 · Obsidian desktop
## Apariencia
Los lanzadores de NoxArk y la sesión de TTY exportan un tema GTK3/GTK4 Obsidian basado en los temas oscuros nativos y una paleta Fusion para Qt5/Qt6 mediante qt5ct/qt6ct. Incluye fondo azul-negro, contraste de texto, acentos cian/violeta y Caskaydia Mono. Se aplica también a las aplicaciones lanzadas por Wofi, incluido Btrfs Assistant, con las preferencias de Qt del usuario respetadas. No se cambia PAM, Polkit, permisos o el gestor de sesión. Un Qt5ct/Qt6ct sin configuración personal puede copiar los valores predeterminados según su comportamiento upstream; si ya hay un archivo personal, prevalece. Si un programa tiene su propia interfaz (Electron, OBS, aplicaciones libadwaita) puede requerir elegir modo oscuro en sus propios ajustes. No se promete uniformidad pixel a pixel de todas las aplicaciones. La configuración de root no se modifica.
- Para revertir temporalmente en una aplicación Qt, abrir desde Kitty con `QT_QPA_PLATFORMTHEME= btrfs-assistant` (sin sudo). Para GTK, `GTK_THEME=Adwaita:dark app`. No borres ningún archivo de preferencias.
- Obsidian: selecciona modo oscuro en Apariencia. Puedes copiar voluntariamente `$NOXARK_HOME/config/obsidian/noxark.css` al directorio `.obsidian/snippets/` de tu bóveda y activarlo desde Apariencia → Fragmentos CSS. No se crean, leen ni modifican bóvedas automáticamente.

## Notas y capturas
- Wofi → **NoxArk Obsidian**: base de conocimiento Markdown local. El paquete se obtiene de Extra; no se distribuye su binario en nuestro ZIP. Para una futura ISO revisar licencia/redistribución.
- Wofi → **NoxArk CherryTree**: cuadernos jerárquicos de trabajo/auditoría. Conserva las notas Neovim existentes por Super+P en Trabajo. Las bóvedas/cuadernos se crean por el usuario. No se sincronizan de forma predeterminada.
- **Print** o Wofi → **NoxArk Screenshot**: seleccionar región con slurp, capturar con grim, anotar con Swappy. **Super+Print** o Screenshot Full: todo el escritorio. Para guardar usa Ctrl+S del editor. Directorio local Imágenes/NoxArk/Capturas (XDG Pictures fallback ~/Pictures). La captura temporal se limpia al cerrar el editor; no se envía ni copia automáticamente al portapapeles. Guarda solo lo autorizado; no confundas captura con evidencia preservada.
- **Super+Shift+R** o Wofi → **NoxArk Recording (OBS)**: abrir OBS Studio; añade fuente Screen Capture (PipeWire) o Window Capture (PipeWire) y elige la pantalla/ventana en el portal. Revisa audio, rutas y contenido antes de pulsar Iniciar grabación. No se inicia ni transmite automáticamente.

## Herramientas DarkArc
Wofi → **NoxArk Toolkits** muestra los 100 nombres de los manifiestos Audit30/Audit70 que ya estaban presentes como módulos opcionales. No significa que estén instalados: la GUI consulta pacman local y muestra Instalado/Pendiente; ofrece plan de paquetes y el instalador previamente confirmado de módulos. Sus categorías permiten instalar subconjuntos red/auditoría/wireless/forense. Ningún botón ejecuta herramientas, escaneos o ataques. Se mantienen repositorios oficiales exclusivamente; las herramientas GUI que el paquete proporcione tendrán entrada en Wofi; las de CLI se ejecutan desde Kitty, únicamente en entornos propios o autorización expresa. 
Ejemplo de consulta/instalación voluntaria desde TTY:
```bash
~/.local/bin/noxarkctl module-plan audit30
~/.local/bin/noxarkctl module-install audit30
~/.local/bin/noxarkctl module-install audit70
```
La última línea es independiente y opcional. Tras instalar, vuelve a abrir Toolkits o pulsa Actualizar inventario. Recuerda que el instalador hace actualización integral de Arch; verifica respaldo/espacio antes.

## Escritorio simplificado y privacidad
Se eliminan los cuatro perfiles de actividad. **Super+P** o el icono de ojo de Waybar alterna ocultar/mostrar la IP local y pública; no afecta Bluetooth, notificaciones, permisos o aplicaciones. Se guarda la elección por usuario y se suspenden consultas IP externas durante ocultación; no es VPN ni anonimización. Otras aplicaciones y el applet de red aún pueden mostrar datos. Los archivos anteriores de perfiles y notas se conservan en despliegues previos para rollback; si venías de Clase, se mantiene inicialmente la IP oculta. Wofi → NoxArk Evidencias abre la carpeta anterior de trabajo; dock Notas permanece Neovim y Wofi ofrece Obsidian/CherryTree.
Touchpad: desplazamiento natural invertido y gesto horizontal de tres dedos para pasar de escritorio, sin crear escritorios adicionales. La rueda del ratón no cambia. Los atajos Super+1…5 siguen disponibles.

## Aceptación
Probar Btrfs Assistant y firewall en modo oscuro y Unlock tras reinicio; Qt/GTK3/GTK4 y menús de selección, Wofi y contraste; Obsidian/CherryTree sin alterar datos preexistentes; Print, cancelación, guardado, Super+Print; OBS portal Wayland, una grabación de prueba sin datos sensibles; Toolkits consulta de paquetes y cancelar instalación. No ejecutar herramientas contra redes reales para comprobar el catálogo.
