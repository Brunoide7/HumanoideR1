# Primer contacto con el R1 real

Paso a paso de conexión: [`CONEXION_JETSON.md`](CONEXION_JETSON.md).

Scripts para conectarse al R1 por DDS, leer los brazos y hacer el primer movimiento.
Se pueden ensayar **sin robot**, en la notebook, con un gemelo MuJoCo que habla el mismo DDS.

| Archivo | Qué hace |
|---|---|
| `leer_brazos.py` | Solo lee `rt/lowstate` (riesgo cero). |
| `ver_estado.py` | Muestra todo `rt/lowstate`: todas las articulaciones (posición, velocidad, torque, temperatura, voltaje), la IMU y el modo. Solo lee. |
| `listar_topics.sh` | Lista todos los topics DDS que hay en la red del robot (como `ros2 topic list`). Solo escucha. |
| `mover_codo.py` | Oscila los codos ±10° alrededor de la pose actual, con arranque y frenado suaves. En el robot real apaga el control de equilibrio. |
| `brazo_izquierdo.py` | Activa el brazo izquierdo (control de posición) y lo mueve con el teclado, articulación por articulación; el resto en damping. |
| `modo_seguro.py` | Pone el robot en torque cero (`cero`) o damping (`damp`), por el servicio de Unitree o por bajo nivel (`--bajo-nivel`). El robot no se sostiene: colgado o acostado. |
| `respaldo_jetson.sh` | Copia a la notebook la info del sistema, el listado de archivos, el home y las configs de Unitree de la Jetson, más los topics y 10 s de estado. Solo lee. |
| `grabar_estado.py` | Graba `rt/lowstate` a CSV. |
| `sim_r1.py` | Simulación MuJoCo del R1 "colgado" que publica `rt/lowstate` y escucha `rt/lowcmd`. |
| `r1_comun.py` | Índices de motor A5/A7 y ganancias (de los ejemplos oficiales). |

## Instalación (Ubuntu 22.04 o 24.04)

Se usa un entorno con Python 3.10 para no tocar el Python del sistema (24.04 trae 3.12).

```bash
sudo apt install -y git cmake build-essential
curl -LsSf https://astral.sh/uv/install.sh | sh          # reabrir la terminal después
uv venv ~/unitree-env --python 3.10
source ~/unitree-env/bin/activate

cd ~ && git clone -b releases/0.10.x https://github.com/eclipse-cyclonedds/cyclonedds
cd cyclonedds && mkdir build install && cd build
cmake .. -DCMAKE_INSTALL_PREFIX=../install -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF
cmake --build . --target install -j4

export CYCLONEDDS_HOME=~/cyclonedds/install
cd ~ && git clone https://github.com/unitreerobotics/unitree_sdk2_python
uv pip install -e ~/unitree_sdk2_python mujoco
cd ~ && git clone --depth 1 https://github.com/unitreerobotics/unitree_mujoco
```

## Ensayo en simulación (sin robot)

```bash
# Terminal 1
source ~/unitree-env/bin/activate
python3 sim_r1.py --scene ~/unitree_mujoco/unitree_robots/r1/scene.xml

# Terminal 2
source ~/unitree-env/bin/activate
python3 leer_brazos.py lo --arm A7            # ver números
python3 mover_codo.py lo --arm A7 --sim       # ver moverse los codos
```

El modelo de simulación es el R1 de 7 grados de libertad (A7); usar `--arm A7` en simulación.

## Robot real

1. IP fija en la notebook: `192.168.123.222/24`, sin gateway. `ping 192.168.123.164` (Jetson).
2. `ip a` → anotar la interfaz (p. ej. `enp3s0`).
3. `python3 leer_brazos.py enp3s0 --arm A5` → mover un brazo a mano y ver cambiar los valores.
4. **Robot colgado o sentado y sujeto, alguien con el control remoto:**
   `python3 mover_codo.py enp3s0 --arm A5`
5. Al terminar: damping con el control remoto.

Si los motores 20, 21, 27 y 28 no cambian al mover las muñecas a mano, el robot es A5.
