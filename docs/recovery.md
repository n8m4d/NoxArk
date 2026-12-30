# Recuperación 0.6 preview

- Actualiza Arch completamente antes de instalar dependencias. El perfil no modifica la configuración del bootloader ni los dotfiles originales.
- Ante un fallo de despliegue, la referencia current se conserva hasta verificar el nuevo directorio. Los directorios interrumpidos siguen disponibles: no los actives manualmente.
- Si editaste archivos gestionados, guarda una copia de esos cambios y compara con la versión original. No se sustituirán automáticamente. Los ajustes en local.lua se conservan.
- Si la sesión gráfica falla, entra por TTY (Ctrl+Alt+F3), sal de la sesión problemática y prueba rollback si hay un despliegue previo. Si es la primera instalación, desktop-deactivate permite iniciar tu sesión normal de Arch; no restaura paquetes.
- Desactivar y reactivar no eliminan paquetes ni preferencias. Conserva tu copia de seguridad previa; estas operaciones no revierten las actualizaciones completas de Arch.
- Si falla pacman, consulta el error y no borres automáticamente su bloqueo.
- SHA256SUMS detecta corrupción respecto al manifiesto; autentica el artefacto desde una fuente de confianza. No ejecutes un paquete desconocido.

## Verificación de desarrollo
En Debian, sin instalar paquetes del sistema, se ejecutaron siete scripts de regresión simulados con éxito y `bash tests/network-profile.sh`, que descargó la revisión fijada y activó, verificó, repitió, desactivó y reactivó el perfil en un HOME temporal. Se comprobó el rechazo de modificaciones, archivos inesperados, enlaces alterados, revisión inválida, bloqueo concurrente y dependencias faltantes. No equivale a una prueba gráfica, instalación de paquetes Arch ni compatibilidad funcional de plugins Yazi.

Se contrastaron además los 50 nombres de paquetes de escritorio y 10 de módulos con los índices core.db y extra.db x86_64 descargados el 29 de diciembre de 2026 desde https://geo.mirror.pkgbuild.com/. Todos estaban presentes. El inventario y las versiones observadas constan en catalog-2026-12-29.tsv; el comprobador tests/catalog.py analiza los índices sin instalar nada. Esta comprobación no resuelve aún dependencias transitivas ni verifica la instalación real de los paquetes.
