# Prueba de salida de fase 1 · Pendiente
1. En VirtualBox preparar Arch Linux x86_64 mínimo, systemd, usuario normal, pacman, red NAT y sin escritorio. Como referencia usar 2 CPU, 4 GB y 32 GB de disco dinámico. Conservar una instantánea limpia. No se distribuye esta VM.
2. Copiar el proyecto a la cuenta de prueba. Abrir una TTY con esa cuenta. El inventario solamente consulta datos locales. Conservar los resultados fuera de Git porque pueden contener información interna.
3. Dentro del proyecto ejecutar el bloque siguiente. Solo el operador crea evidence/ y los registros. No se requiere acceso de administrador.

```bash
(
 set -eu
 umask 077
 mkdir -p evidence
 bash tests/check.sh
 bash noxark.sh baseline > evidence/antes.txt
 bash bin/noxarkctl baseline > evidence/despues.txt
 diff -u <(grep -v '^root_free_KiB=' evidence/antes.txt) <(grep -v '^root_free_KiB=' evidence/despues.txt)
)
```

4. Exigir salida 0, comparar los inventarios y revisar cualquier ruta existente. Registrar fecha, kernel, versión del paquete y resultado. El espacio libre puede variar por los propios informes. Verificar aparte que no cambien los archivos de configuración mediante la instantánea. Esta prueba no valida la aceleración gráfica.
5. Aceptar la fase cuando existan ambos inventarios, sin cambios inesperados. Siguiente hito con plan --kb latam en una VM limpia y otra con configuración previa de Kitty.

## Alcance de cambios
Durante 0.1.0 no se autorizan escrituras del programa. La fase 2 mantendrá plan en modo de lectura. En versiones posteriores, previa confirmación, gestionar únicamente paquetes oficiales seleccionados, archivos enumerados bajo XDG_CONFIG_HOME y respaldos privados bajo XDG_STATE_HOME. Registrar por separado acciones de sistema en /var/lib/noxark/. No sobrescribir enlaces simbólicos, preferencias locales, servicios ajenos, red, particiones ni arranque. Si la restauración detecta una edición del usuario, conservarla y avisar.
