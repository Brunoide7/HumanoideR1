# Conexión al R1 y a su Jetson – paso a paso

Guía para conectarse al humanoide Unitree R1 EDU desde una notebook con Ubuntu (probado con 24.04).

## Datos de la red del robot

| Equipo | IP | Notas |
|---|---|---|
| Notebook | `192.168.123.222/24` | IP fija, sin gateway |
| Jetson (PC2, desarrollo) | `192.168.123.164` | Usuario `unitree`; clave: completar (`____`) |
| Placa de control de movimiento | `192.168.123.161` | De Unitree, no se toca |
| Variante de brazo | **A5** | Confirmado con el respaldo; usar `--arm A5` |

- Middleware: DDS (CycloneDDS 0.10.x), dominio 0. Topics principales: `rt/lowstate` (estado) y `rt/lowcmd` (comandos).
- Interfaz de red de la notebook (adaptador USB): `enx7cc2c6437ca0`. En otra PC, verla con `ip -br link`.

---

## A. Preparación de la notebook (una sola vez)

1. **Instalar el SDK**, con Python 3.10 en un entorno aislado. Los comandos están en `README.md`, sección "Instalación".
2. **Bajar los scripts:**
   ```bash
   git clone -b claude/blissful-dirac-bd1tjo https://github.com/brunoide7/humanoider1 ~/humanoider1
   ```
3. **Crear el perfil de red del robot.** No se activa todavía, y el Wi-Fi sigue dando internet:
   ```bash
   nmcli con add type ethernet ifname enx7cc2c6437ca0 con-name R1 ipv4.method manual ipv4.addresses 192.168.123.222/24 ipv4.never-default yes ipv6.method disable
   ```
4. **Permitir la red del robot en el firewall** (DDS usa UDP y multicast):
   ```bash
   sudo ufw allow from 192.168.123.0/24
   ```
5. **Crear una clave SSH** (Enter a todo):
   ```bash
   ssh-keygen -t ed25519
   ```

---

## B. Cada vez que se trabaja con el robot

### 1. Robot (antes de tocar la notebook)
- Batería cargada. Se prende con el control remoto a mano.
- Comprobar que se sabe poner en **damping** con el control remoto: es el freno de emergencia.
- Para cualquier prueba que mueva motores: **robot colgado** (pórtico o grúa), o acostado o sentado y sujeto.
- Una persona tiene el control remoto y no toca el teclado.

### 2. Cable y red
Conectar el adaptador USB-Ethernet al **puerto de desarrollo** del robot y activar el perfil:
```bash
nmcli con up R1
```
El orden importa: primero el cable, después `nmcli con up R1`. Sin cable la interfaz queda `DOWN` y DDS da el error `does not match an available interface`.

### 3. Verificar que responde
```bash
ping -c 3 192.168.123.164
```
La Jetson tarda 1 o 2 minutos en arrancar después de prender el robot.

### 4. Entrar a la Jetson por SSH
```bash
ssh unitree@192.168.123.164
```
Para no escribir la clave cada vez (una sola vez):
```bash
ssh-copy-id unitree@192.168.123.164
```
Para salir: `exit`.

### 5. Copiar archivos entre la notebook y la Jetson
De la notebook a la Jetson:
```bash
scp ~/archivo unitree@192.168.123.164:~
```
De la Jetson a la notebook:
```bash
scp unitree@192.168.123.164:~/archivo ~/
```
Carpetas enteras: agregar `-r`.

### 6. Hablar con el robot por DDS desde la notebook
En cada terminal nueva, activar el entorno:
```bash
source ~/unitree-env/bin/activate
```
Leer los brazos (no mueve nada):
```bash
python3 ~/humanoider1/robot_real/leer_brazos.py enx7cc2c6437ca0 --arm A7
```
Si aparecen números y cambian al mover un brazo a mano, la conexión está completa.

### 7. Al terminar
1. Damping con el control remoto.
2. Si se corrió un script que libera el modo de movimiento (`mover_codo.py`, `brazo_izquierdo.py`, `modo_seguro.py --bajo-nivel`), **reiniciar el robot** para volver al modo normal.
3. Apagar el robot y desactivar la red:
   ```bash
   nmcli con down R1
   ```

---

## C. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `does not match an available interface` | Interfaz sin cable o sin IP | Cable conectado y `nmcli con up R1` |
| `ping` no responde | Cable en otro puerto, Jetson arrancando, IP mal | Puerto de desarrollo; esperar 2 min; `ip a show enx7cc2c6437ca0` tiene que mostrar `192.168.123.222` |
| Ping OK pero los scripts no reciben nada | Firewall o interfaz equivocada | `sudo ufw disable` para probar; revisar el nombre con `ip -br link` |
| `ModuleNotFoundError: unitree_sdk2py` | Entorno no activado | `source ~/unitree-env/bin/activate` |
| `modo_seguro.py` responde `code≠0` | El control de Unitree está liberado | Usar `--bajo-nivel` o reiniciar el robot |

## D. Reglas de seguridad
1. Siempre leer (`leer_brazos.py` / `ver_estado.py`) antes de mandar comandos.
2. Robot colgado para todo lo que use `rt/lowcmd`.
3. Alguien con el control remoto listo para damping.
4. Nunca dos programas publicando en `rt/lowcmd` a la vez.
5. Amplitudes chicas al principio; subir de a poco.
