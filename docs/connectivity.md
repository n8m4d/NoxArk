# Bluetooth, Mullvad y estado de red en NoxArk 0.9 preview

La base incorpora BlueZ, BlueZ-utils, Blueman, Mullvad VPN, WireGuard, iproute2 y curl. Mullvad VPN 2026.6-1 está en Extra de Arch y depende del paquete mullvad-vpn-daemon (incluye CLI mullvad y mullvad-daemon.service). Mullvad advierte que su aplicación distribuida por Arch no es mantenida ni soportada por ellos. No requiere AUR. Consulta https://mullvad.net/en/help/install-mullvad-app-linux y https://archlinux.org/packages/extra/x86_64/mullvad-vpn/.

## Activación
Al instalar, NoxArk pregunta por separado si quieres habilitar e iniciar Bluetooth y el daemon de Mullvad. No empareja dispositivos, no crea cuentas, no inicia sesión, no modifica kill switch/lockdown, no activa conexiones VPN a propósito. Si ya hay configuración de Mullvad, el daemon puede ejecutar sus ajustes previos; revisa el aviso. Si declinas o falta el servicio, puedes hacerlo más tarde mediante:

```bash
bash noxark.sh connectivity-setup
```

Se conservan registros privados de estados de servicio antes/después en el directorio de estado. No se cambia el gestor de red: un módulo opcional connectivity prepara NetworkManager y editor/plug-in OpenVPN, pero no habilita NetworkManager automáticamente para evitar conflictos con tu configuración de red existente. Los módulos de DarkArc conservan otras utilidades VPN.

El clic izquierdo del indicador BT abre Blueman, donde puedes iniciar el emparejamiento. El clic del indicador VPN abre Mullvad. Introduce tu cuenta directamente en la aplicación y elige el servidor allí. La cuenta no se incluye en NoxArk ni en archivos de pruebas.

## Waybar
- LAN: IP de origen de una consulta local de ruta del kernel, sin enviar paquetes.
- MULLVAD ?: daemon conectado pero salida no verificada; la IP mostrada es local.
- VPN ?: interfaz VPN aparente o conexión de NetworkManager activa, no demuestra tráfico protegido.
- MULLVAD ✓: el servicio de verificación de Mullvad confirmó esa IP pública en una consulta reciente, no es garantía de todas las conexiones o ausencia de fugas.
- IP … NO MULLVAD: la consulta de salida no detectó una IP de Mullvad.
- SIN RED: no se identificó ruta local.

Clic derecho en VPN hace una comprobación HTTPS a https://am.i.mullvad.net/json y muestra la IP pública como máximo durante 90 segundos, con antigüedad en el tooltip; la caché privada de ejecución debe coincidir con el estado local de ruta/VPN. La solicitud revela la IP de salida al servicio de comprobación de Mullvad. No se contacta ese servicio por defecto en segundo plano. Si quieres actualización automática aproximadamente cada 60 s **mientras se detecte una VPN**, ejecuta conscientemente dentro de NoxArk:

```bash
nx-net auto-on
```

Para desactivarla: `nx-net auto-off`. Super+P o el icono de ojo oculta direcciones y suspende la consulta externa en segundo plano y por clic derecho mientras estén ocultas. La comprobación es una sola salida HTTP; para pruebas IPv4/IPv6, DNS/WebRTC y fugas usa https://mullvad.net/check y configura la aplicación según tus necesidades. No confíes solo en el color.

Super+Shift+Q abre Kitty sin la configuración NoxArk como respaldo gráfico. Si la GPU falla, usa Ctrl+Alt+F3 y la TTY. No se fuerza renderizado por software. No se desinstala Foot de instalaciones anteriores automáticamente.

Pruebas de desarrollo: estados sintéticos de Bluetooth, daemon VPN, interfaz, caché y privacidad; confirmación de servicios con mocks. Ningún dispositivo físico ni cuenta VPN real fue conectado en estas pruebas. 

El panel prioriza IP, VPN y Bluetooth y deja los indicadores detallados de CPU/RAM disponibles en btop (perfil Defensa), para reducir el riesgo de saturar pantallas de 1366 px. El tooltip contiene la fecha y la IP completa. La distribución visual en hardware real sigue pendiente.


## Advanced Network Configuration y Firewall (0.9.8)
Waybar muestra un icono de red sin SSID ni IP adicional. Clic abre `nm-connection-editor`; clic derecho inicia `nm-applet --indicator` sólo si NetworkManager ya está activo, no se encuentra abierto. El interruptor de IP no oculta el applet; ciérralo antes de compartir pantalla si sus menús revelan información de red. No se activa ni migra un gestor de redes existente. En instalación limpia futura, configurar NetworkManager de manera deliberada en Calamares. 

`firewall-setup` es independiente del instalador: si firewalld ya está activo, conserva su configuración; si detecta otro firewall de systemd activo o habilitado, se detiene. No detecta todas las configuraciones manuales nftables. Confirma sólo desde TTY local después de revisar el sistema y las conexiones VPN. Después, Firewall Setup (Wofi) abre firewall-config. No se cambian zonas, reglas o políticas automáticamente. Verifica VPN y redes de laboratorio antes de usar como sistema principal.
