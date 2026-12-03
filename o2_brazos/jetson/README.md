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

## Cuidado

- **Nunca dos programas mandando motores a la vez:** si alguien está trabajando con el robot por cable,
  desde la Jetson solo `--solo-verificar` y `ver_estado.py`.
- **Si se corta el Wi-Fi, se corta el ssh y el programa muere de golpe** (sin rampa de salida). Hasta
  tener el lanzador por órdenes, mover motores desde la Jetson solo con el robot colgado y el control
  remoto en la mano.
- Los resultados quedan en la Jetson, en `~/o2/o2_brazos/resultados/`.
