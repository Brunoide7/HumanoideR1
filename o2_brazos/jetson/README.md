# O2 en la Jetson del R1

Para la presentación no hay cable: el programa que mueve los brazos tiene que correr **en la Jetson**
(conectada por cable interno a los motores) y la notebook solo le manda órdenes por Wi-Fi.
Esta carpeta pone `alcanzar_poses.py` a andar en la Jetson.

| Dato | Valor |
|---|---|
| Jetson | Orin NX, aarch64, Ubuntu 20.04, Python del sistema 3.8 |
| Por Wi-Fi del robot | `unitree@10.42.0.1` |
| Por cable | `unitree@192.168.123.164` |
| Red de los motores, vista desde la Jetson | interfaz **`eth10`** |
| Carpeta nuestra en la Jetson | `~/o2` (no usar `~/humanoide`: es una copia vieja de otro) |
| Entorno Python | `~/miniforge3/envs/o2` (Python 3.10, pinocchio, casadi, CycloneDDS) |

Nada se instala fuera de la carpeta de `unitree`. No se toca el sistema, ROS, el `.bashrc` ni el
entorno `teleimager` de otro equipo.

## Instalar (una vez)

En la notebook, conectada al Wi-Fi del robot, desde la carpeta del repo:

```bash
bash o2_brazos/jetson/enviar_a_jetson.sh
```

```bash
ssh -t unitree@10.42.0.1 'bash ~/o2/o2_brazos/jetson/instalar_jetson.sh'
```

Tarda unos minutos: baja unos 500 MB y compila `cyclonedds`. Termina con `imports OK`.
Si cambia el código, alcanza con volver a correr `enviar_a_jetson.sh` (el instalador no hace falta).

## Correr (en la Jetson)

Siempre con `correr.sh`: arma un entorno limpio, sin ROS ni la configuración de CycloneDDS del
`.bashrc`, que rompen Python 3.10. Las rutas son relativas a `~/o2`.

```bash
ssh unitree@10.42.0.1
```

Verificar las poses (no mueve nada):

```bash
bash ~/o2/o2_brazos/jetson/correr.sh o2_brazos/alcanzar_poses.py --iface eth10 --solo-verificar
```

Leer el estado de los motores (no mueve nada):

```bash
bash ~/o2/o2_brazos/jetson/correr.sh robot_real/ver_estado.py eth10
```

Mover los brazos: los mismos comandos que en la notebook, con `--iface eth10`. Por ejemplo:

```bash
bash ~/o2/o2_brazos/jetson/correr.sh o2_brazos/alcanzar_poses.py --iface eth10 --motion --solo-sostener 10
```

## Lanzador desde la notebook (`o2.sh`)

El programa corre en la Jetson dentro de una sesión `tmux` llamada `o2`. **Si se corta el Wi-Fi o se
cierra la notebook, el programa sigue**: termina su secuencia o se detiene de forma segura. Desde la
notebook se mandan solo órdenes cortas. Usa el `tmux` que el instalador pone en el entorno `o2` (no el de apt: el apt de la Jetson tiene dependencias rotas de fábrica, entre `chrony` y `systemd-timesyncd`, y no hay que tocarlo).

En la notebook, desde la carpeta del repo:

| Orden | Qué hace |
|---|---|
| `bash o2_brazos/jetson/o2.sh verificar` | Resuelve las poses en la Jetson. No mueve nada. |
| `bash o2_brazos/jetson/o2.sh motores` | Estado de los motores en vivo. Ctrl+C sale. |
| `bash o2_brazos/jetson/o2.sh robot` | Estado de Unitree (fsm) y botones del control remoto que llegan, durante 15 s. No mueve nada. `robot damp` / `robot stance` / `robot locomocion` cambian el estado (preguntan antes). |
| `bash o2_brazos/jetson/o2.sh quien` | Qué programas de la red leen y escriben cada topic de motores (por ejemplo, si el firmware escucha `rt/arm_sdk`). `--todos`: todos los topics. No mueve nada. |
| `bash o2_brazos/jetson/o2.sh diagnostico` | Por qué no obedece `rt/arm_sdk`: modo, estado de locomoción, brazos sostenidos o flojos, otros programas publicando. No mueve nada. |
| `bash o2_brazos/jetson/o2.sh iniciar <opciones>` | Pregunta las condiciones de seguridad y arranca `alcanzar_poses.py --iface eth10 <opciones>`. Se niega si ya hay uno corriendo. |
| `… o2.sh pausa` / `continuar` / `parar` | Las teclas `p` / `c` / `x`. |
| `… o2.sh enter` | Enter (después de una PARADA en el real: volver y soltar). |
| `… o2.sh soltar` | Devuelve los brazos a Unitree (peso 100 → 0 desde la pose actual) si quedaron tomados. Si el programa muere de golpe en motion mode, esto se hace solo. |
| `… o2.sh analizar` | Por articulación, cuánto se pidió mover, cuánto se movió y el mayor atraso, en la última corrida. |
| `… o2.sh log` | Últimas líneas de lo que imprimió. |
| `… o2.sh ver` | Mirar la sesión en vivo. Para salir **sin cortar el programa**: Ctrl+b y después d. |
| `… o2.sh terminar` | Cierra la sesión, solo si el programa ya terminó. |

La Jetson se busca en `192.168.123.164` (responde por cable y por Wi-Fi). Otra IP: `O2_IP=10.42.0.1 bash o2_brazos/jetson/o2.sh log`.

Ejemplo, prueba A del escalón 1 de motion mode:

```bash
bash o2_brazos/jetson/o2.sh iniciar --motion --solo-sostener 10
```

## Cuidado

- **Nunca dos programas mandando motores a la vez:** si alguien está trabajando con el robot por cable,
  desde la Jetson solo `--solo-verificar` y `ver_estado.py`.
- **Mover motores siempre con `o2.sh iniciar`**, no con `ssh` + `correr.sh` directo: si el Wi-Fi corta
  un ssh común, el programa muere de golpe, sin rampa de salida.
- Con el Wi-Fi cortado no llegan `pausa` ni `parar`: la parada es el **control remoto**, siempre en la
  mano de alguien.
- Los resultados quedan en la Jetson, en `~/o2/o2_brazos/resultados/`.
