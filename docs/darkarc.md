# Continuidad DarkArc en NoxArk

Se recuperaron los inventarios originales instalar-audit30-darkarc.sh e instalar-audit70-darkarc.sh, sin ejecutar los instaladores originales. Los 100 nombres son únicos. Se comprobaron contra los índices oficiales core/extra del 29 de diciembre de 2026; todos figuran en packages/darkarc.tsv con versión y repositorio.

Los comandos de consulta y selección funcionan mediante el gestor modular de NoxArk. No instala las herramientas con el escritorio de forma automática, no modifica permisos/grupos ni habilita servicios, no inicia ningún escaneo ni conexión. Los paquetes se destinan a pruebas legítimas y entornos autorizados. Revisar las dependencias, el espacio, los conflictos y las condiciones de licencia antes de confirmar una instalación.

- audit30: 30 herramientas esenciales.
- audit70: 70 herramientas complementarias.
- darkarc-network: 35 entradas de red.
- darkarc-audit: 30 entradas de auditoría y análisis.
- darkarc-wireless: 14 entradas inalámbricas.
- darkarc-forensics: 21 entradas de análisis forense y reversing.

No hay solapamientos entre Audit30 y Audit70; varios de sus paquetes también existen en el módulo defensa y Pacman evita duplicar paquetes instalados. CherryTree se añadió a productividad. Burp Suite, ffuf, CeWL, SecLists y Penelope eran extras posteriores que no aparecen con esos nombres en los repositorios oficiales consultados, por tanto no se instalarán mediante AUR o scripts externos.

Pacman 7.1 real, usando los índices oficiales dentro del bootstrap aislado, resolvió escritorio + Audit30, escritorio + Audit70 y escritorio + ambas suites sin error. La instalación completa y el funcionamiento de las herramientas no se han probado.

Estimación de descarga del bootstrap de prueba: escritorio + Audit30 594 entradas / 2.10 GB; escritorio + Audit70 626 / 1.46 GB; escritorio + ambas 749 / 2.43 GB. No son tamaños de disco final ni descargas efectivamente realizadas.
