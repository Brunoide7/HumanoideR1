# Teleoperación VR del R1 – simulación (sprint de 5 días)

Objetivo del sprint: **Meta Quest 3S → ver lo que ve el R1 → mover los brazos y que el robot los siga**,
primero en simulación y después en el R1 EDU real, **sin cambiar código entre uno y otro**.

## Estado al 30/11 (workstation sin GPU, sin casco)

| Pieza | Estado |
|---|---|
| `xr_teleoperate` oficial **ya soporta R1** (`--arm R1_A7` / `R1_A5`, v1.6 jul-2026) | ✅ se cae el bloqueante "hay que portarlo" |
| Simulador MuJoCo del R1_A7 en CPU (`r1_sim.py`) con mesada de laboratorio | ✅ tiempo real |
| Puente DDS idéntico al robot (`rt/lowcmd` / `rt/lowstate`, IDL `unitree_hg`, 35 motores) | ✅ teleop oficial se conecta sin modificaciones |
| Cámara de cabeza estéreo 2×640×480 servida con **teleimager** (mismo protocolo que el robot) | ✅ |
| IK oficial (pinocchio + casadi) moviendo los brazos del sim | ✅ probado con casco simulado |
| Casco simulado (`fake_xr.py`) para probar todo sin Quest | ✅ |
| Página WebXR de televuer (`https://<IP>:8012`) | ✅ levanta; **falta probar con la Quest** |
| Manos / efector final | ⏳ sin modelar (`--ee` sin valor) — falta saber qué manos tiene nuestro R1 |
| Cabeza del robot siguiendo la cabeza del operador | ⏳ el controlador R1_A7 la deja fija en 0; en sim la cámara está inclinada 30° |

## Arquitectura (igual en sim y en robot)

```
 Meta Quest 3S (navegador)                         PC de teleoperación
 ┌──────────────────────┐  WebXR https/wss :8012  ┌─────────────────────────────────────┐
 │ poses cabeza+manos ──┼────────────────────────▶│ televuer → IK R1_A7 → ArmController │
 │ ◀── video estéreo ───┼─────────────────────────│      ▲ imagen (ZMQ :55555)    │ DDS  │
 └──────────────────────┘                         └──────┼────────────────────────┼──────┘
                                                         │                        ▼ rt/lowcmd
                                    ┌────────────────────┴───────────┐   ┌──────────────────┐
                                    │ teleimager: cámara de cabeza   │   │ motores (500 Hz) │
                                    │  SIM: r1_sim.py (MuJoCo)       │   │  SIM: r1_sim.py  │
                                    │  REAL: PC2 del robot           │   │  REAL: R1        │
                                    └────────────────────────────────┘   └──────────────────┘
   Sim = DDS dominio 1 (--sim)  ·  Real = DDS dominio 0 por la interfaz cableada al robot
```

## Cómo correr

```bash
bash sim/setup_env.sh          # una vez por PC (sin sudo): micromamba, repos fijados, entorno "tv", certificado
```

**Sin casco** (demo completo, abre la ventana del simulador y la "vista del casco"):
```bash
bash sim/run_fake_demo.sh reach      # o: wave / idle
bash sim/run_fake_demo.sh reach --a5 # con brazos A5, como nuestro R1 (confirmado el 1/12)
```
El simulador acepta `--arm A5` y `--pose-inicial colgado` (brazos caídos, como arranca el R1 real; por defecto arranca en cero = codo a 90°): `bash sim/run_sim.sh --arm A5 --pose-inicial colgado`. O2 usa el A5: ver `o2_brazos/O2_brazos.md`.
Ventana del sim: izquierda = cámara de espectador, derecha = ojo izquierdo del robot. Tecla `o` = resetear mesada, `q` = salir.

**Con la Quest 3S** (dos terminales):
```bash
bash sim/run_sim.sh
```
```bash
bash sim/run_teleop.sh               # imprime la URL para la Quest; luego tecla r para empezar, q para salir
```

## Checklist Quest 3S (mañana en el CUDAR)

1. Quest y PC en **la misma red** (idealmente router propio 5 GHz; el Wi-Fi institucional suele bloquear tráfico entre clientes).
2. En la PC: `bash sim/setup_env.sh` (regenera el certificado con la IP de esa PC). Si hay firewall: `sudo ufw allow 8012`.
3. En la Quest, navegador → `https://<IP-PC>:8012/?ws=wss://<IP-PC>:8012` → *Avanzado → Continuar* (certificado autofirmado).
4. Botón **Virtual Reality / Enter VR** → aceptar permisos de seguimiento.
5. Arrancar con controles (`--input-mode controller`, default del script). Después probar manos: `bash sim/run_teleop.sh --hand`.
6. Postura inicial: brazos relajados, codos a 90°, manos a la altura de la cintura **antes** de apretar `r` (el robot arranca desde ahí).
7. Medir: latencia percibida, tasa de cuadros en el casco, si el estéreo se ve cómodo (ajustar `--fovy` / `--cam-pitch` en `run_sim.sh`).

Sin casco pero con Chrome en la PC: la extensión *Immersive Web Emulator* (Meta) emula una Quest y sirve para probar la página WebXR.

## Pasaje al R1 real – lo que hay que confirmar antes

- [x] **Variante de brazo**: **A5** (confirmado el 1/12) → `--a5` en `run_teleop.sh` y `--arm A5` en `run_sim.sh`.
- [ ] **Manos** del R1 EDU: ¿Dex3 / Inspire / BrainCo? → define `--ee` y el modelo de mano a agregar al sim.
- [ ] **Seguridad: `R1_A7`/`R1_A5` NO soportan motion mode** → teleop pone al robot en *debug mode* (sin control de locomoción/equilibrio). **El robot tiene que estar colgado de la grúa/soporte o sentado.** Parada de emergencia a mano, un responsable solo para eso.
- [ ] PC cableada a la red del robot (192.168.123.x). Averiguar la IP de la PC2 del R1 y si ya corre `teleimager` (por defecto 192.168.123.164).
- [ ] `bash sim/run_teleop.sh --real --iface <interfaz-cableada> --img-ip <IP-PC2>`.
- [ ] Primera prueba con ganancias bajas y movimientos lentos; comparar ganancias kp/kd del controlador con las del sim.

## Tareas en paralelo para el equipo (desde mañana)

| Quién | Tarea | Entregable |
|---|---|---|
| G2 Teleop (camino crítico) | Quest 3S contra el sim en la PC del CUDAR; medir latencia y fps | video + números |
| G2 Teleop | Averiguar variante de brazo, manos e IP/servicios de la PC2 del R1 | checklist de arriba completo |
| G1 Simulación | Modelo de manos en `r1_sim.py` + agarre de vasos/tubos; mesada con medidas reales del lab | escena v2 |
| G1 Simulación | Cabeza del robot siguiendo la cabeza del operador (pitch/yaw), en sim primero | flag nuevo |
| G3 Percepción | Overlay en el casco con etiquetas de reactivos (B1) | prototipo |
| Escenografía | Mesada, vasos con agua/colorante, iluminación para la cámara | lista de materiales |

## Archivos

- `r1_sim.py` – simulador (MuJoCo + DDS + teleimager). `--help` para opciones.
- `fake_xr.py` – casco simulado; sólo reemplaza la entrada WebXR, el resto es código oficial.
- `setup_env.sh`, `run_sim.sh`, `run_teleop.sh`, `run_fake_demo.sh` – scripts.
- `../third_party/` – repos de Unitree (no versionados, los baja `setup_env.sh` en commits fijos).

**Compatibilidad:** el R1 corre Ubuntu 22.04. El entorno `tv` usa Python 3.10 (el de 22.04) y CycloneDDS 0.10.2
(la misma serie que ROS 2 Humble), todo desde conda-forge/pip sin apt, así que `setup_env.sh` funciona igual en 22.04 y 24.04.
No hace falta GPU dedicada: MuJoCo corre en CPU y renderiza con OpenGL (iGPU alcanza). ROS 2 no es necesario para la teleop.

Notas técnicas: el modelo es el mismo URDF que usa la IK (`assets/r1/r1_a7.urdf`, torso fijo a 0,78 m), así
sim e IK coinciden. En GPUs integradas el visor interactivo de MuJoCo y el render de cámara se traban entre sí:
por eso la ventana es OpenCV (`--mj-viewer` existe pero desactiva la cámara). DDS no usa `lo` (sin multicast):
deja que CycloneDDS elija la interfaz.
