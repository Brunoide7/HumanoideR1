# O2 – Brazos y torso

Documentación del objetivo O2 del sprint de teleoperación (1/12 → 7/12/2026).
Responsables: Bruno y Anabella. Se actualiza el mismo día de cada avance.

**Qué se busca:** controlar las articulaciones del robot del torso para arriba, de forma precisa y segura, con el robot fijo frente a una mesa.
**Logrado mínimo:** en simulación, los brazos llegan a 3 posiciones mandadas por script, registrando pedido y alcanzado, sin pasar los límites, con el procedimiento escrito para el robot real.
**Logrado ideal:** lo mismo en el robot real (colgado o sentado), a velocidad reducida, con la parada de emergencia probada.

---

## Estado

| Tema | Estado | Dónde |
|---|---|---|
| Variante de brazo y articulaciones | ✅ **A5** (confirmado en el robot) | [Articulaciones del R1 A5](#articulaciones-del-r1-a5) |
| Comandos por DDS en debug mode, robot real | ✅ Probado el 1/12 (codo, brazo por teclado, torque cero) | `robot_real/` |
| Simulación con nuestro brazo (A5) | ✅ `sim/r1_sim.py --arm A5` | `sim/` |
| IK oficial de xr_teleoperate: 3 poses en simulación | ✅ **Mínimo logrado el 2/12**: 6/6 llegadas, error máx. 9,7 mm | `alcanzar_poses.py`, `resultados/` |
| Límites de velocidad y de rango | ✅ En simulación | [Seguridad](#seguridad-del-script) |
| Parada de emergencia (software) | ✅ En simulación: teclas, Ctrl+C y corte de `rt/lowstate` | [Seguridad](#seguridad-del-script) |
| Procedimiento para el robot real | ✅ Escrito | [Procedimiento](#procedimiento-en-el-robot-real) |
| 3 poses en el robot real | ⏳ Pendiente (ideal) | |
| Postura de trabajo frente a la mesa | ⏳ Pendiente | |
| Motion mode (arm SDK): brazos sobre la locomoción de Unitree | ✅ En simulación (3/12): `--motion`, rampas de peso, parada que devuelve los brazos. ✅ Robot real (4/12), colgado, en el modo caminar (fsm 811): prueba de codos OK. Solo funciona en ese modo | [Motion mode](#motion-mode-arm-sdk) |
| Correr en la Jetson (sin cable, órdenes por Wi-Fi) | ✅ Instalado en la Jetson el 3/12; IK y lectura de motores por `eth10` OK; lanzador `o2.sh` (tmux) OK sin mover motores. ⏳ Mover motores desde la Jetson | [jetson/README.md](jetson/README.md) |
| Cadena completa con casco simulado en A5 (`run_fake_demo.sh --a5`) | 🟡 Lista; falta correrla en una PC con OpenGL | |

---

## Articulaciones del R1 A5

Del respaldo del robot (1/12) y de `R1_A5_JointIndex` en xr_teleoperate. Rangos del URDF oficial `assets/r1/r1_a5.urdf`.

| Motor DDS | Articulación | Rango (rad) | Rango (°) | kp/kd oficial (debug) |
|---|---|---|---|---|
| 12 | cintura roll | — | — | 50 / 3 (va a 0 al iniciar) |
| 13 | cintura yaw | — | — | 50 / 3 (va a 0 al iniciar) |
| 15 / 22 | hombro pitch (izq / der) | −3,14 … 2,09 | −180 … 120 | 50 / 2 |
| 16 / 23 | hombro roll | izq −0,23 … 2,48 · der −2,48 … 0,23 | izq −13 … 142 | 50 / 2 |
| 17 / 24 | hombro yaw | −1,92 … 1,92 | −110 … 110 | 40 / 2 |
| 18 / 25 | codo | −0,98 … 2,19 | −56 … 125 | 40 / 2 |
| 19 / 26 | muñeca roll | −1,92 … 1,92 | −110 … 110 | 30 / 2 |
| 29 / 30 | cabeza pitch / yaw | — | — | 15 / 1 (va a 0 al iniciar) |

Los motores 14 (cintura pitch) y 20, 21, 27 y 28 (muñeca pitch/yaw) **no existen** en nuestro R1.
Durante el sprint el torso queda fijo: el controlador oficial lleva cintura y cabeza a 0 al iniciar y no las mueve más.

**Cero articular ≠ brazo colgado.** Con todas las articulaciones en 0, el R1 tiene el **codo a 90°** y la mano adelante, a la altura de la cintura (0,33; ±0,14; −0,02). El robot real arranca con los **brazos colgados**: codo ≈ +1,3 rad (75°), mano en (0,11; ±0,15; −0,30). Son los ángulos medidos el 1/12. El simulador arranca en cero salvo que se use `--pose-inicial colgado`.

- `alcanzar_poses.py` **arranca desde la pose actual, sea cual sea**, y al final vuelve a ella. Probado en simulación desde las dos poses.
- **Riesgo en la teleoperación oficial (`teleop_hand_and_arm.py`):** el controlador oficial arranca con objetivo = 0. Al crearlo, antes de apretar `r`, **los brazos suben de colgados a 90° de golpe** (límite de salto de 30 rad/s). Al salir (`ctrl_dual_arm_go_home`) vuelven a 0, no a colgados. En el simulador no se nota, porque arranca en 0. **En el robot real hay que evitarlo:** para la integración, usar el controlador con arranque desde la pose actual de `alcanzar_poses.py` (clase `ControladorSeguro`) y una rampa lenta hacia la pose de trabajo. Hay que llevarlo a la reunión del 4/12.

**Sistema de referencia de la IK** (lo que O1 le tiene que pasar a O2): la cintura del robot, con x adelante, y a la izquierda, z arriba, en metros. El punto controlado (`L_ee`/`R_ee`) está 20 cm por delante del eje de la muñeca roll. Con el brazo en cero, la mano está en (0,33; ±0,14; −0,02).

---

## Cómo correrlo (simulación)

Una vez por PC (Ubuntu 22.04 o 24.04, sin sudo):
```bash
bash sim/setup_env.sh
```
Si falla la descarga de micromamba (paso 1/5), bajalo de GitHub y volvé a correr el setup:
```bash
mkdir -p ~/.local/bin && curl -sSL -o ~/.local/bin/micromamba https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-linux-64 && chmod +x ~/.local/bin/micromamba
```

Terminal 1, el simulador con nuestro brazo, arrancando con los brazos colgados como el robot real:
```bash
bash sim/run_sim.sh --arm A5 --pose-inicial colgado --no-camera
```
(`--no-camera` evita el aviso de teleimager; ver Problemas conocidos.)
Terminal 2, las 3 poses:
```bash
~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --sim
```
Solo verificar que las poses son alcanzables, sin mover nada:
```bash
~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --sim --solo-verificar
```
Teleoperación completa con el casco simulado, en A5:
```bash
bash sim/run_fake_demo.sh reach --a5
```

Las poses se editan en `o2_brazos/poses_o2.yaml`: posición en metros y, opcionalmente, orientación en grados.

### Problemas conocidos

- **`WARNING [Teleimager] head_camera produced no new frame for 0.5s`, repetido.** La PC no llega a renderizar la cámara de cabeza a 30 fps (habitual con gráficos integrados, o con la IK corriendo al mismo tiempo). **No afecta a los brazos:** van por DDS, aparte del video. Para O2 conviene usar el simulador sin cámara (`bash sim/run_sim.sh --arm A5 --no-camera`). Si hace falta la cámara: `--eye 240x320 --fps 15`. Si `glxinfo -B` muestra `llvmpipe`, la PC renderiza con la CPU: usar la PC del CUDAR para las demos con cámara.

---

## Qué hace `alcanzar_poses.py`

Usa la **IK y el controlador oficiales** de xr_teleoperate (`R1_A5_ArmIK`, `R1_A5_ArmController`), el mismo código que la teleoperación. Lo que se valida acá es lo que va a mover el casco.

1. Resuelve la IK de **todas** las poses antes de mover. Descarta las que tienen un error mayor a 25 mm o quedan a menos de 5° de un límite articular.
2. Inicializa el controlador oficial en debug mode. Cabeza y cintura van a 0 en 3 s.
3. Para cada pose, recorre una trayectoria de mínimo jerk en el espacio articular, a velocidad ≤ `--vel`, con compensación de gravedad en cada punto. Espera a que llegue (error < 2°), se queda quieto 1,5 s y promedia la medición.
4. Vuelve a la pose inicial.
5. Guarda los resultados en `o2_brazos/resultados/<fecha>_<sim|real>/`:
   - `resultados.csv`: pedido, IK, alcanzado, errores, margen a límites y tiempo;
   - `serie.csv`: objetivo y medido de las 10 articulaciones a 50 Hz;
   - `resumen.md`: la tabla para esta documentación.

### Cambios respecto del controlador oficial (y por qué)

| Oficial | Problema | En nuestro script |
|---|---|---|
| Al iniciar, `q_target = 0`: los brazos van a cero | En el real, salto brusco desde donde estén | Arranca **sosteniendo la pose actual** |
| `velocity_limit = 30 rad/s` | No es una velocidad de trayectoria: es cuánto puede adelantarse el comando respecto de lo **medido** | Velocidad real limitada por **nuestra trayectoria** (`--vel`); el límite oficial queda como protección contra saltos (`--salto-max`, 10 rad/s = 2,3° por ciclo) |
| `simulation_mode=True` desactiva ese límite | La simulación no probaría lo mismo que el real | Usamos siempre `simulation_mode=False` |

**Hallazgo del 2/12.** Con el límite oficial bajado a 0,5 rad/s, el brazo **no llega**: el comando queda a 0,002 rad de lo medido, la fuerza resultante (kp·error) no vence el rozamiento y el brazo se queda quieto. El monitor lo detectó como "el brazo no sigue al objetivo". Por eso la velocidad se limita con la trayectoria y no con ese parámetro. **Ojo O1/integración:** en la teleoperación oficial ese parámetro es lo único que limita la velocidad, y por defecto vale 30 rad/s.

---

## Seguridad del script

| Mecanismo | Qué hace | Probado en sim |
|---|---|---|
| Verificación previa de IK | No manda poses inalcanzables ni a menos de 5° de un límite | ✅ |
| Velocidad máxima | 0,5 rad/s en sim; **0,3 rad/s (17°/s) por defecto en el real** | ✅ |
| Ganancias | kp × 1,0 en sim; **kp × 0,5 por defecto en el real** | ✅ (sim) |
| Salto máximo del comando | 2,3° por encima de lo medido | ✅ |
| Monitor de rango (100 Hz) | Articulación > 3° fuera del límite → PARADA | (no se disparó) |
| Monitor de seguimiento | Error > 30° durante 1,5 s (choque o bloqueo) → PARADA | ✅ |
| Monitor de comunicación | > 0,5 s sin `rt/lowstate` → PARADA | ✅ (matando el simulador) |
| Tecla `p` / `c` | Pausa (congela) / continúa desde donde quedó | ✅ |
| Tecla `x` / Ctrl+C | PARADA | ✅ |

**PARADA** = los brazos se congelan en la posición actual (con compensación de gravedad) y el programa sigue sosteniéndolos hasta que se pone **damping con el control remoto** y se presiona Enter. Se congela en vez de aflojar porque, colgado, un brazo que se afloja cae.

**Parada de emergencia física:** el control remoto (damping), en la mano de una persona sin otra tarea. Es la que manda sobre todo lo anterior.

---

## Procedimiento en el robot real

**Personas:** el operador (teclado) y el responsable de la parada (control remoto, sin otra tarea).
**Antes:** el script corrió completo en simulación ese mismo día, con las mismas poses.

1. **Robot:** batería cargada; probar el damping con el control remoto; **robot colgado** (pies sin apoyar) o sentado y sujeto; zona de los brazos libre (alcance aprox. 0,5 m adelante y a los costados).
2. **Red:** cable al puerto de desarrollo y activar el perfil:
   ```bash
   nmcli con up R1
   ```
   ```bash
   ping -c 3 192.168.123.164
   ```
3. **Lectura sin mover nada:** con el entorno `unitree-env` activado (el de `robot_real/`):
   ```bash
   python3 robot_real/ver_estado.py enx7cc2c6437ca0
   ```
   Revisar temperaturas y que no haya códigos de error en la columna `estado`.
4. **Verificar las poses** (no mueve nada):
   ```bash
   ~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --iface enx7cc2c6437ca0 --solo-verificar
   ```
5. **Primera corrida, más lenta de lo normal.** El robot arranca con los brazos colgados; el script parte de ahí y vuelve ahí al final:
   ```bash
   ~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --iface enx7cc2c6437ca0 --vel 0.2 --kp-escala 0.5
   ```
   - Escribir `SI`. El robot pasa a debug mode, y cabeza y cintura van a 0 en 3 s.
   - **Probar la parada:** en la primera pose, apretar `p` (se congela) y después `c`. En la segunda, apretar `x`: los brazos se congelan. El responsable pone **damping** y el operador presiona Enter.
6. **Segunda corrida completa** (velocidad por defecto, 0,3 rad/s), filmando para el video del entregable:
   ```bash
   ~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --iface enx7cc2c6437ca0
   ```
7. **Si el brazo cae por el peso o no llega** (TIMEOUT): subir `--kp-escala` de a 0,1 (máximo 1,0). Si se mueve a los tirones: bajar `--vel`.
8. **Al terminar:** damping, **reiniciar el robot** para volver al modo normal y desactivar la red:
   ```bash
   nmcli con down R1
   ```
9. Copiar en esta documentación la tabla de `o2_brazos/resultados/<fecha>_real/resumen.md`, más el video.

**Diferencias esperables con la simulación:** latencia, ganancias, rozamiento real y compensación de gravedad imperfecta. El error de posición va a ser mayor; el criterio es que **llegue sin pasar límites**.

---

## Motion mode (arm SDK)

**Qué es:** el robot sigue en su modo normal de locomoción (servicio `ai_sport` de Unitree: piernas, equilibrio, joystick y app funcionan) y nosotros comandamos solo el tren superior publicando en `rt/arm_sdk`. Es lo que xr_teleoperate llama *motion mode* (`--motion`). El sprint sigue en debug mode; esto es el paso siguiente.

| | Debug mode (por defecto) | Motion mode (`--motion`) |
|---|---|---|
| Control de Unitree | Apagado (`Enter_Debug_Mode`) | Activo |
| Tópico | `rt/lowcmd`, todos los motores | `rt/arm_sdk`: brazos, cabeza y cintura |
| Robot | Colgado sí o sí | Colgado (primeras pruebas), después parado y caminando |
| Al terminar | Sostiene hasta damping + Enter; después hay que reiniciar | Devuelve los brazos a Unitree; el robot sigue normal |

**El peso `mode_pr`:** en el R1, el mensaje de `rt/arm_sdk` lleva en `mode_pr` un peso de 0 a 100 entre nuestro comando y el de Unitree (en G1/H1 se usa un motor libre para eso). 0 = brazos de Unitree; 100 = nuestros.

**Qué hace el script con `--motion`:**
1. No apaga el control de Unitree. En el real, consulta el modo del robot y se niega si está en debug mode (hay que reiniciarlo).
2. **Toma los brazos sin moverlos:** el peso sube de 0 a 100 en `--rampa` segundos (2 s), sosteniendo la pose medida. Cabeza y cintura quedan donde están (el oficial pone el peso en 100 de una y las lleva a 0).
3. Hace las 3 poses igual que en debug mode (misma IK, trayectoria, límites y monitor).
4. **Devuelve los brazos:** al terminar o en una PARADA, si los brazos están lejos de la pose inicial (la de Unitree), vuelven despacio; recién ahí el peso baja de 100 a 0 en 2 s. En el real, después de una PARADA, espera Enter antes de volver (para que el operador mire que el camino esté libre); Ctrl+C devuelve los brazos sin volver.

**Por qué volver antes de soltar:** en la simulación, soltar a mitad de una pose hizo que los brazos fueran a la pose de Unitree a 2,5–3 rad/s. Volviendo primero, al soltar no se mueven (0,01 rad/s).

**Cómo correrlo en simulación:** el simulador escucha también `rt/arm_sdk` y mezcla según el peso. Como su torso está fijo, el "control de Unitree" del sim es un PD que sostiene la pose inicial: prueba el tópico, las rampas y la parada, **no el equilibrio**.
```bash
bash sim/run_sim.sh --arm A5 --pose-inicial colgado --no-camera
```
```bash
~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --sim --motion
```
Resultado del 3/12 (`resultados/20261203_210002_sim_motion/`): 6/6 llegadas, mismos errores que en debug mode (2,1 / 8,9 / 9,7 mm).

**Escalones en el robot real:**
1. Colgado, en modo locomoción: las pruebas de abajo y las 3 poses a velocidad baja.
2. Parado, con la soga de la grúa floja pero puesta, sin caminar: las 3 poses.
3. Caminando con el joystick, brazos quietos en una pose (`--solo-sostener`).
4. Recién después: mover los brazos mientras camina, despacio.

### Escalón 1: pruebas en el robot colgado

**Robot:** recién prendido (si se usó debug mode antes, reiniciarlo), en su modo normal de locomoción, arrancado como siempre con la grúa: pies apenas apoyados o en el aire, según el procedimiento de Unitree. Una persona con el control remoto. Red levantada (`nmcli con up R1`).

Cada prueba es un comando; en todas hay que escribir `SI` al empezar. Anotar lo que se ve en la tabla de resultados.

| # | Prueba | Comando (`P=~/micromamba/envs/tv/bin/python`, `I=enx7cc2c6437ca0`) | Qué mirar |
|---|---|---|---|
| 0 | Modo del robot | (lo hace cualquier prueba al arrancar) | La línea `modo del robot: '…'`. Anotar el nombre. Si dice debug mode, reiniciar. |
| 1 | Tomar y soltar sin mover | `$P o2_brazos/alcanzar_poses.py --iface $I --motion --solo-sostener 10` | Al tomar y al soltar los brazos **no se mueven**. El desvío final tiene que ser de pocos grados. |
| 2 | Corte del programa | La misma prueba 1 con `--solo-sostener 30`; a los 10 s, desde otra terminal: `pkill -9 -f alcanzar_poses` | Qué hacen los brazos sin rampa de salida: ¿vuelven solos a Unitree (cuán rápido), quedan rígidos, se aflojan? Si quedan rígidos o flojos, Unitree no tiene timeout y hay que tenerlo en cuenta. |
| 3 | Cintura con `mode = 0` | `$P o2_brazos/alcanzar_poses.py --iface $I --motion --solo-sostener 15 --cintura liberar` | Empujar suave la cintura con la mano: ¿la sostiene Unitree (resiste igual que antes) o queda floja? Si la sostiene, para caminar conviene `--cintura liberar`. |
| 4 | 3 poses, despacio | `$P o2_brazos/alcanzar_poses.py --iface $I --motion --vel 0.2 --kp-escala 0.5` | Que lleguen (6/6) y la parada: `p`/`c` en la primera pose, `x` en la segunda (los brazos vuelven despacio después de Enter). |
| 5 | ¿Respeta `tau`? | La prueba 4 de nuevo, agregando `--sin-gravedad` | Comparar el error con la prueba 4. Si es mucho mayor, el robot **sí** usa nuestro `tau`. Si es igual, lo ignora (o compensa la gravedad él). En la simulación, sin gravedad el error sube de 10 a 150 mm y hay TIMEOUT. |
| 6 | Modo del control remoto | Probar la prueba 1 en los modos de locomoción que tenga el remoto | En qué modos funciona `rt/arm_sdk`. |

Al terminar: damping con el control remoto si hace falta y `nmcli con down R1`. Con motion mode **no** hace falta reiniciar (no se tocó el debug mode).

---

## Resultados

### 2/12 – Simulación, R1 A5 (entregable mínimo)
Velocidad máx. 0,5 rad/s · kp × 1,0 · `resultados/20261202_201422_sim/`

| pose | brazo | pedido (m) | alcanzado (m) | error pos (mm) | error orient. (°) | margen límites (°) | tiempo (s) | llegó |
|---|---|---|---|---|---|---|---|---|
| mesa_cerca | izq | (0.300, 0.250, 0.000) | (0.301, 0.248, 0.000) | 2.2 | 3.8 | 38.8 | 1.7 | sí |
| mesa_cerca | der | (0.300, −0.250, 0.000) | (0.301, −0.248, 0.000) | 2.2 | 3.8 | 38.8 | 1.7 | sí |
| mesa_lejos | izq | (0.450, 0.200, 0.000) | (0.443, 0.198, 0.005) | 8.9 | 6.2 | 27.7 | 2.9 | sí |
| mesa_lejos | der | (0.450, −0.200, 0.000) | (0.443, −0.198, 0.005) | 8.9 | 6.3 | 27.7 | 2.9 | sí |
| lateral | izq | (0.200, 0.350, 0.000) | (0.205, 0.343, 0.003) | 9.7 | 17.2 | 43.6 | 4.3 | sí |
| lateral | der | (0.200, −0.350, 0.000) | (0.205, −0.343, 0.003) | 9.7 | 17.2 | 43.6 | 4.3 | sí |

**Desde brazos colgados** (`--pose-inicial colgado`, `resultados/20261202_232249_sim/`): mismos errores (2,1 / 8,9 / 9,7 mm), 6/6 llegadas. La primera pose tarda 5,2 s en vez de 1,7 s, porque el recorrido es mayor, y al final los brazos vuelven a colgados.

**Lectura:** el error es casi todo de la IK (2–10 mm), no del seguimiento. La IK prioriza la posición, y con 5 articulaciones por brazo no puede cumplir a la vez posición y orientación. El error de orientación (hasta 17° en `lateral`) es esperable en el A5. Para la teleoperación implica que **la orientación de la mano del operador se va a seguir solo en parte**.

---

## Bitácora

- **1/12** – Conexión al robot real; brazos A5 confirmados; comandos por `rt/lowcmd` (codo, brazo izquierdo por teclado, torque cero/damping); respaldo de la Jetson.
- **2/12** – Simulación A5 agregada (`r1_sim.py --arm A5`, `run_fake_demo.sh --a5`). Script `alcanzar_poses.py` con IK y controlador oficiales: 3 poses, 6/6 llegadas en sim, error máx. 9,7 mm. Parada probada (teclas, Ctrl+C, corte de `rt/lowstate`). Hallazgo: el `velocity_limit` oficial no sirve como límite de velocidad (ver arriba). Simulador con `--pose-inicial colgado` (como el real): las 3 poses se alcanzan igual. Riesgo detectado: la teleop oficial sube los brazos de colgados a 90° de golpe al arrancar. En este entorno no hay OpenGL, así que la demo con casco simulado en A5 queda por correr en una PC con pantalla.

- **3/12** – Motion mode (`--motion`): el script publica en `rt/arm_sdk` con rampas del peso `mode_pr` (0→100 al tomar, 100→0 al soltar) y vuelve a la pose inicial antes de soltar. El simulador escucha `rt/arm_sdk` y mezcla según el peso. En sim: 6/6 llegadas; parada con Ctrl+C a mitad de pose sin movimientos bruscos al soltar.
- **3/12** – Jetson relevada por Wi-Fi (`unitree@10.42.0.1`): tiene internet, miniforge (con un entorno `teleimager` de otro equipo), una copia vieja del repo en `~/humanoide` (no es git) y la red de motores en `eth10`. El `.bashrc` carga ROS Foxy y un `CYCLONEDDS_URI`: hay que correr con entorno limpio. Instalador `jetson/instalar_jetson.sh` (entorno conda `o2` propio, `cyclonedds` compilado contra CycloneDDS 0.10.5) y `jetson/correr.sh`.
- **3/12** – Instalado en la Jetson (`~/o2`, entorno `o2`): `--solo-verificar` da los mismos errores que en la notebook y `ver_estado.py eth10` lee todos los motores (~950 Hz, sin errores). `tmux` va en el entorno: el apt de la Jetson tiene un conflicto de fábrica (`chrony` / `systemd-timesyncd`) que no tocamos. Lanzador `o2.sh` probado con `verificar` por Wi-Fi.
- **3/12** – Robot real colgado, desde la Jetson con `o2.sh`, modo del robot `'ai'`. Prueba 1 (tomar y soltar sin mover): OK, desvío 0,0°. Prueba 2 (`pkill -9` sosteniendo): no se movió nada, pero no prueba nada porque la pose pedida era la misma que tenía. Prueba A2 (`--prueba-codo 15`): **los codos no se movieron** (pedido 98° / 96°, medido 82,9° / 81,5°, TIMEOUT a los 20 s). El robot no está obedeciendo `rt/arm_sdk`. Sospecha principal: el robot estaba en damping (los brazos flojos; el brazo derecho había cambiado de pose entre dos lecturas) y Unitree solo mezcla `rt/arm_sdk` cuando su control de locomoción está activo. Se agregó `robot_real/diagnostico_arm_sdk.py` (`o2.sh diagnostico`, solo lee): modo, estado de locomoción (FSM), si los brazos están sostenidos y si hay otro programa publicando.
- **3/12** – Diagnóstico: el robot estaba en torque cero (`fsm_id=0`); el `rt/lowcmd` a ~430 Hz es del propio Unitree (35 motores con kp 0). Con el control remoto se pasó a stance (`fsm_id=4`): Unitree sostiene los brazos (kp 100 hombros y codos, 50 muñecas, cintura 300, piernas 200) y los lleva a codos 46°. **A2 en stance: tampoco se movió** (pedido 61°, medido 46,2° / 46,3°, TIMEOUT). Mensajes con CRC y `mode_machine` correctos. Siguiente: `o2.sh quien` para ver si el firmware tiene algún lector de `rt/arm_sdk`.
- **4/12** – `o2.sh quien`: el firmware **sí** lee `rt/arm_sdk` (proceso `r1_controller`, el mismo que escribe `rt/lowcmd` y atiende `rt/api/sport`). También lo escribe un `python3` de Unitree (el servicio de gestos de brazos, `rt/api/arm`), pero no estaba publicando durante las pruebas (0 msg/s). Hipótesis: como en el G1 (README de xr_teleoperate: `--motion` solo en "Regular mode", R1+X), `r1_controller` solo aplica `rt/arm_sdk` en locomoción (fsm 811), no en stance (4). `alcanzar_poses.py --motion` ahora muestra el fsm, se niega en 0/1 y avisa en 4.
- **4/12** – **Motion mode anda en el robot real.** Con el robot colgado en el modo caminar del control remoto (`fsm_id=811`), A2 (`--prueba-codo 15`): codos de 49° / 48° a 63,1° / 62,8°, llegó en 1,6 s, desvío al sostener 0,5°, vuelta y devolución a Unitree sin saltos (`resultados/20261204_080107_real_motion/`). **En stance (4) y flojo (0/1) Unitree ignora `rt/arm_sdk`; solo lo aplica en locomoción (811).** Sentido del codo: el robot coincide con el modelo de la IK (URDF): codo 0° = antebrazo hacia adelante, ángulos positivos lo bajan/estiran (colgando flojo ≈ 80°). +15° movió el antebrazo hacia atrás, como predice el modelo.
- **4/12** – B2 (`--prueba-codo -15` y `pkill -9` sosteniendo): **los brazos quedaron congelados** en la última pose. `r1_controller` no tiene timeout en `rt/arm_sdk`: sigue aplicando el último comando con peso 100. Se agregó `robot_real/soltar_brazos.py` (`o2.sh soltar`: toma la pose actual y baja el peso 100 → 0 en 4 s) y `jetson/sesion.sh`, que corre dentro del tmux y, si en motion mode el programa termina mal, suelta los brazos solo (probado en sim con `kill -9`).

## Pendientes

- [ ] Correr `bash sim/run_fake_demo.sh reach --a5` en una PC con pantalla (falta confirmar que la cadena completa con casco simulado anda en A5).
- [ ] Robot real: procedimiento de arriba (entregable ideal) y video.
- [ ] Postura de trabajo frente a la mesa: barrido de alcance del A5 con la IK y recomendación de altura y distancia de la mesa, para escenografía.
- [ ] Integración: arranque de la teleop real desde la pose actual (no ir a 0 de golpe).
- [ ] Motion mode en el robot real (colgado, modo caminar, fsm 811): codos OK el 4/12. Faltan: corte del programa (B2), cintura, 3 poses, `--sin-gravedad`; después parado en el piso y caminando.
- [ ] Jetson: instalar, `--solo-verificar` y `ver_estado.py eth10`; después, el lanzador de órdenes por Wi-Fi (el programa no puede depender del ssh).
- [ ] Reunión del 4/12: en el evento no hay cable; la teleoperación con casco también tiene que correr en la Jetson o la PC ir cableada. Plantearlo con O1 y G2.
- [ ] Reunión del 4/12: acordar con O1 el formato de las poses de muñeca (sistema de referencia de arriba) y el `velocity_limit` de la teleoperación real.
