# Contexto para un chat nuevo: O2 (brazos y torso) del Unitree R1, CUDAR – UTN Córdoba

Estado al 4/12/2026. Pegar este archivo al empezar un chat nuevo.

## Proyecto

- Robot humanoide **Unitree R1 EDU** del CUDAR, con brazos **A5** (5 articulaciones por brazo) y manos **Dex3**. Se va a presentar ante el gobernador y el intendente de Córdoba.
- **Demo:** laboratorio químico/biológico (con agua o sustitutos) teleoperado con realidad virtual. El operador, en otra habitación con casco VR, ve las cámaras del robot. Sin fecha: se presenta cuando esté listo.
- **Roadmap:** documento en Claude Docs, https://claude.ai/artifact/M2Hrf3j7pysFizJGhT32p4. Hay que actualizar ese, no crear otro.
- **Sprint de teleoperación (30/11 → 7/12):** objetivos O1 casco, O2 brazos y torso, O3 manos. **Bruno (el usuario) y Anabella lideran O2.**
- **Repos:**
  - **GitHub `brunoide7/humanoider1` (público):** el nuestro. Rama de trabajo `claude/blissful-dirac-bd1tjo`. En la notebook está clonado en `~/humanoider1`.
  - **GitLab del equipo:** clonado en la notebook en `~/humanoide`, rama `o2-brazos`. Se sincroniza con `bash paquete_gitlab/copiar_a_gitlab.sh ~/humanoide`. Claude no hace commits ahí: Bruno hace add y commit.
- **Notebook de Bruno:** Ubuntu 24.04. Entornos: `unitree-env` y `tv` (micromamba en `~/micromamba`, para el simulador).

## Qué hay en el repo (lo de O2)

- **`o2_brazos/alcanzar_poses.py`:** lleva los dos brazos por 3 poses (`poses_o2.yaml`: `mesa_cerca`, `mesa_lejos`, `lateral`) con la IK y el controlador oficiales de xr_teleoperate (`R1_A5_ArmIK`, `R1_A5_ArmController`).
  - Cómo mueve: trayectoria de mínimo jerk, velocidad limitada, compensación de gravedad (pinocchio), arranque desde la pose actual.
  - Monitor de seguridad: corte de `rt/lowstate`, articulación fuera de límites, o brazo que no sigue al objetivo (más de 30° durante 1,5 s) → PARADA.
  - Teclas: `p` pausa, `c` continuar, `x` PARADA. Después de una PARADA en el robot real, Enter = volver despacio y soltar.
  - Registros en `o2_brazos/resultados/<fecha>_<modo>/`: `serie.csv` (50 Hz), `resultados.csv`, `resumen.md`.
  - Opciones: `--sim`, `--iface`, `--motion`, `--vel`, `--kp-escala`, `--rampa`, `--solo-sostener SEG`, `--prueba-codo GRADOS`, `--cintura {sostener,liberar}`, `--sin-gravedad`, `--solo-verificar`.
- **`sim/`:** simulador MuJoCo `r1_sim.py` que habla DDS igual que el robot (dominio 1). Escucha `rt/lowcmd` y `rt/arm_sdk` y mezcla según el peso `mode_pr`. Sin pantalla: `bash sim/run_sim.sh --arm A5 --no-viewer --no-camera --iface lo`.
- **`o2_brazos/jetson/`:** para correr en la Jetson del robot, sin cable.
  - `instalar_jetson.sh`: entorno conda `~/miniforge3/envs/o2` con Python 3.10, pinocchio, casadi, cyclonedds compilado y tmux.
  - `correr.sh`: ejecuta con un entorno limpio, sin ROS ni el `CYCLONEDDS_URI` del `.bashrc`.
  - `enviar_a_jetson.sh [IP]`: copia los archivos a `~/o2` en la Jetson.
  - `sesion.sh`: lo que corre dentro de tmux. Si en motion mode el programa termina mal, suelta los brazos solo.
  - **`o2.sh`:** lanzador que se usa desde la notebook. El programa corre en la Jetson dentro de tmux (sesión `o2`) y sobrevive si se corta el Wi-Fi.
- **`o2.sh` (en la notebook, desde `~/humanoider1`):**

  | Orden | Qué hace |
  |---|---|
  | `verificar` | Resuelve las poses. No mueve. |
  | `motores` | Estado de los motores en vivo. |
  | `iniciar <opciones>` | Pide confirmación SI y arranca `alcanzar_poses.py --iface eth10 …`. |
  | `pausa`, `continuar`, `parar`, `enter`, `si` | Teclas para el programa que corre. |
  | `log [n]` | Últimas líneas de lo que imprimió. |
  | `ver` | Mirar la sesión (salir con Ctrl+b d). |
  | `terminar` | Cierra la sesión, solo si el programa ya terminó. |
  | `diagnostico` | Modo, estado de locomoción (fsm), brazos sostenidos o flojos, quién publica `rt/arm_sdk` y `rt/lowcmd`. Solo lee. |
  | `quien [--todos]` | Qué programas de la red leen y escriben cada topic DDS. Solo escucha. |
  | `robot [ver\|damp\|stance\|locomocion]` | Ver el estado y los botones del control, o cambiar el estado. **`locomocion` nunca se probó.** |
  | `soltar` | Devuelve los brazos a Unitree: baja el peso 100→0 desde la pose actual. |
  | `analizar` | Análisis por articulación de la última corrida, incluidos los movimientos que no pidió nuestro programa. |

- **`robot_real/`:** `diagnostico_arm_sdk.py`, `quien_escucha.py`, `estado_robot.py`, `soltar_brazos.py`, `ver_estado.py`, `r1_comun.py`, `modo_seguro.py`.
- **Documentación:** `o2_brazos/O2_brazos.md` (estado, bitácora, pendientes), `o2_brazos/guia_o2.html` (guía para el equipo), `o2_brazos/README.md`, `o2_brazos/jetson/README.md`.

## Datos del robot

- **Jetson (PC2):** Orin NX, aarch64, Ubuntu 20.04, ROS Foxy en el `.bashrc`.
  - Acceso: `ssh unitree@192.168.123.164`. Esa IP responde tanto por el Wi-Fi (AP) del robot como por cable. Bruno ya cargó su clave con `ssh-copy-id`.
  - Interfaz hacia los motores: **`eth10`**.
  - **No tocar:**
    - el apt del sistema: tiene un conflicto de fábrica `chrony` / `systemd-timesyncd`. **No correr `apt --fix-broken install`**;
    - ROS y el `.bashrc`;
    - el entorno `teleimager` de otro equipo;
    - `~/humanoide` en la Jetson, que es una copia vieja de otro.
  - Todo lo nuestro va en `~/o2` y `~/miniforge3/envs/o2`.
- **Índices de motor (A5):**
  - cintura roll 12, cintura yaw 13
  - brazo izquierdo 15–19 (hombro pitch, roll y yaw, codo, muñeca roll); brazo derecho 22–26 (mismo orden)
  - cabeza 29 y 30
  - En el vector de 10 de los brazos: izquierdo 0–4, derecho 5–9; los codos son el 3 y el 8.
- **Sentido del codo (coincide con el URDF):** 0° = antebrazo hacia adelante; positivo = el antebrazo baja y se estira; negativo = sube. Colgando flojo da unos 80°; en stance de Unitree, unos 46°.
- **Programas de Unitree en la red** (`o2.sh quien`):
  - `r1_controller`: lee `rt/arm_sdk`, escribe `rt/lowcmd` (unos 430 Hz) y atiende `rt/api/sport`.
  - `basic_service`: lee `rt/lowcmd` y publica `rt/lowstate`.
  - Un `python3` de Unitree (pid 1536): **servicio de gestos de brazos**. Escribe `rt/arm_sdk` y atiende `rt/api/arm`.
  - Otros: `vui_service` (voz), `unitreeWebRTCClientMaster` (app), `motion_switcher_service`, `battery_guard`, etc.

## Motion mode (`rt/arm_sdk`): lo que aprendimos en el robot real

- **Qué es:** controlamos solo el tren superior; Unitree mantiene piernas y equilibrio, y el joystick y la app siguen funcionando.
  - En el R1 el peso es `msg.mode_pr`, de 0 a 100: cuánto pesa nuestro comando frente al de Unitree.
  - `MotionSwitcherClient.CheckMode()` debe devolver `'ai'`. Un nombre vacío significa debug mode.
- **Unitree solo aplica `rt/arm_sdk` en el modo caminar** (`fsm_id=811`), que se pone con el control remoto. En torque cero (0), damping (1) y stance (4) lo ignora.
  - Así se pierde un día de pruebas "sin movimiento".
  - `alcanzar_poses.py --motion` ahora muestra el fsm, se niega en 0/1 y avisa en 4.
- **Estados de la máquina de locomoción** (API LocoClient del R1: 7001 GetFsmId, 7101 SetFsmId): 0 torque cero, 1 damping, 4 stance, 811 locomoción.
- **Prueba de codos OK (4/12, fsm 811):** `--prueba-codo 15`, de 49° a 63°, llegó en 1,6 s, desvío 0,5°, soltó bien.
- **Si nuestro programa muere de golpe (`kill -9`), los brazos quedan congelados.** Unitree no tiene timeout y sigue aplicando el último comando con peso 100.
  - Solución: `soltar_brazos.py` y `sesion.sh`, que suelta sola. Probado en sim; **en el robot real todavía no.**
- **Prueba de 3 poses** (`--motion --vel 0.2 --kp-escala 0.5`, robot **parado en el piso** en modo caminar): PARADA de seguridad "el brazo no sigue al objetivo (37° durante 1,5 s)" en la primera pose. Todavía no se analizó qué articulación fue.
  - Sospecha: el robot ignora el `tau` de compensación de gravedad, y con kp × 0,5 los hombros no levantan el brazo.
  - Pendiente: `o2.sh analizar` y comparar con `--sin-gravedad` o con `--kp-escala 1`.
- **INCIDENTE (último hecho, 4/12):** con el programa en PARADA, esperando el Enter y sosteniendo los brazos quietos, **el robot levantó los dos brazos hacia los costados, dos veces, sin que nadie mandara comandos.** Lo apagaron y lo volvieron a prender.
  - Sospecha principal: un **gesto de Unitree** (servicio de gestos, que también escribe `rt/arm_sdk`), disparado por el control remoto, la app o la voz.
  - Nuestro programa, en ese estado, solo repite la pose congelada.
  - **Pendiente antes de seguir moviendo:**
    1. `o2.sh terminar`, `git pull && bash o2_brazos/jetson/enviar_a_jetson.sh 192.168.123.164`, `o2.sh analizar`. La sección "Movimientos que NO pidió nuestro programa" dice si el movimiento vino de afuera (puede faltar el final del registro por el apagado).
    2. Preguntar si alguien tocó el control, tenía la app abierta o le habló al robot.
    3. Hacer que `alcanzar_poses.py` detecte otro publicador en `rt/arm_sdk` (o movimientos no pedidos) y se detenga.

## Reglas de seguridad

- Nunca solo. Siempre hay una persona con el control remoto, sin otra tarea.
- Primero simulación, después el robot real.
- Velocidad reducida.
- Nunca dos programas mandando motores a la vez (a veces un compañero trabaja con el robot por cable).
- Sin actualizar firmware.
- Por defecto el robot va colgado. Bruno decidió hacer las pruebas de motion mode con el robot parado en el piso. **En el piso, el damping del control hace caer al robot:** usarlo solo si se cae.
- Mover motores siempre con `o2.sh iniciar`, no con un ssh directo: si se corta el Wi-Fi, el programa sigue en tmux.

## Plan de motion mode

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Script `--motion` | ✅ |
| 2 | El simulador escucha `rt/arm_sdk` | ✅ |
| 3 | Robot real | Codos ✅; corte ✅ (se congela → soltar automático); 3 poses ❌ (PARADA por atraso); incidente de brazos sin comando por aclarar |
| 4 | Parado con la grúa floja | |
| 5 | Caminar con el joystick y los brazos quietos | |
| 6 | Brazos moviéndose mientras camina | |

Después: probar `--cintura liberar` y comparar con `--sin-gravedad`.

## Otros pendientes

- Batería: bajó de 32 V a 29 V.
- En la reunión del 4/12, plantear que la teleoperación VR también va a necesitar la Jetson (o un cable).
- Sincronizar el GitLab (`copiar_a_gitlab.sh`) y que Bruno haga el commit.
- Usar `o2.sh robot locomocion` solo después de probarlo con cuidado; mientras, el modo se cambia con el control.

## Cómo le gusta trabajar a Bruno

- Respuestas en español rioplatense, con pasos numerados simples y comandos listos para copiar, uno por bloque.
- Explicar qué va a pasar en el robot antes de cada prueba.
- Evitar la jerga: frases como "tomar/soltar" lo confundieron; decir "nuestro programa controla los brazos" o "se los devuelve a Unitree".
- Es ingeniero electrónico, hace un doctorado en IA en el borde y es docente de ROS 2.
