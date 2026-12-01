# Contexto completo: Proyecto Humanoide R1 – CUDAR (UTN Córdoba)

> Documento para darle contexto a una IA que no conoce el proyecto. **La IA va a trabajar con Anabella**, estudiante de Ingeniería en Sistemas de Información y miembro del equipo. Domina el software, pero no necesariamente la robótica ni la electrónica: ver la sección 18 (cómo ayudarla) y la sección 19 (glosario). Estado al 1 de diciembre de 2026. Fuentes:
> - El documento **"Sprint Teleoperación R1 – Objetivos al 7/12"** (30/11/2026). Es lo **más reciente** y **manda** sobre todo lo demás.
> - El roadmap vivo (Claude Doc, revisión 16).
> - Los documentos de apoyo del repositorio y las conversaciones anteriores.
>
> **Cómo leer este documento:** la sección 0 describe el trabajo actual, con el alcance reducido. Las secciones 1 a 18 describen la visión y el roadmap completos. Siguen siendo el norte a largo plazo, pero algunos datos técnicos quedaron superados por el sprint. Cada caso está marcado con ⚠️.

---

## 0. ESTADO ACTUAL: sprint de teleoperación (1/12 al 7/12/2026), con el alcance reducido

### 0.1 Qué cambió respecto del roadmap completo

| Tema | Roadmap completo (secciones 1–18) | **Sprint actual (vigente)** |
|---|---|---|
| Alcance | Laboratorio completo: AR, CO₂, voz, autonomía, gemelo, caminata | **Solo la base de la teleoperación**, en 3 partes separadas: casco, brazos y torso, manos |
| Soporte del R1 en xr_teleoperate | "No lo soporta, hay que portarlo" (bloqueante número uno) | **Lo soporta desde la v1.6** (`--arm R1_A5` o `R1_A7`). No se construye desde cero: hay que hacerlo andar con este R1 y entender cada parte |
| Casco | Modelo a confirmar | **Meta Quest 3S con 2 controles** |
| Simulador | Isaac Sim / Isaac Lab (MuJoCo como alternativa) | **MuJoCo con la carpeta `sim/` del repo.** Corre en CPU, sin placa de video, y habla igual que el robot |
| Middleware | ROS 2 Humble | **No hace falta ROS 2 para teleoperar.** Se usa DDS directo (CycloneDDS 0.10.x) y unitree_sdk2 |
| Caminata | Imprescindible (locomoción nativa) | **Fuera.** El robot queda fijo frente a la mesa, en *debug mode*, colgado o sentado |
| Organización | Grupos G1–G4 más coordinación | **3 objetivos (O1, O2, O3), con un líder técnico cada uno** (todavía a definir), más una tarea de soporte de red |
| Fuera del sprint | — | Caminata, integración de las 3 partes (es la semana siguiente), escenografía (la resuelve otro equipo, "el Guille"), voz y autonomía |

### 0.2 Conceptos técnicos clave del sprint

- **Cadena:** el operador mueve las manos → el casco las captura (O1) → la PC calcula el movimiento de los brazos con IK (O2) y de las manos con retargeting (O3) → el robot devuelve el video al casco con **teleimager**.
- **IK de brazos:** recibe la pose de la muñeca (posición y orientación) y calcula los ángulos de cada articulación del brazo.
- **Retargeting de manos:** traduce los dedos del operador a la mano del robot, que tiene otra forma y otro número de articulaciones.
- **Dos computadoras en el robot:**
  - La **PC1** controla los motores y viene cerrada de fábrica: no se toca.
  - La **PC2** es una NVIDIA Jetson (modelo a confirmar) con Ubuntu, pensada para desarrollo. Las cámaras están conectadas ahí y ahí corre el servidor de video, por eso hace falta su IP. Antes de tocar la PC2 se hace una copia de seguridad y se avisa.
- **Debug mode:** se apaga el control de equilibrio propio del robot y la PC comanda cada motor. Sin equilibrio, el robot no se sostiene: va colgado o sentado.
- **Dos redes:**
  - La PC se conecta al robot **por cable**, en la red interna del robot (192.168.123.x).
  - El Quest se conecta a la PC **por WiFi**, en otra red (puerto 8012, HTTPS con certificados).
- **De la simulación al robot real:** el mismo código corre en los dos cambiando opciones (red, IP, variante de brazo). Lo que cambia es la física: ganancias, latencia, calibración. La primera prueba de cada cosa en el robot real va lenta y con ganancias bajas.
- **Qué cubre hoy `sim/`:**
  - Tiene brazos con IK, cámara estéreo, mesada y un casco simulado (`fake_xr.py`).
  - **Falta** el modelo de las manos y que la cabeza siga al operador (la cámara queda fija).
  - Prueba sin casco: `bash sim/run_fake_demo.sh reach`.

### 0.3 Hardware y software del sprint

- **Robot:** Unitree R1 EDU. Los brazos son **A5 o A7**, a confirmar. No tiene modo de movimiento: se opera en debug mode.
- **Manos:** modelo **a confirmar el 1/12**. Define qué SDK usa O3.
- **Casco:** Meta Quest 3S. Puede salir del CUDAR; lo tiene el líder de O1.
- **PC del CUDAR:**
  - RTX 5070 Ti con Ubuntu 22.04.
  - El entorno base se instala el 1/12 o el 2/12.
  - El acceso remoto queda habilitado hacia el fin de semana.
- **PCs personales:** Ubuntu 22.04 o WSL. MuJoCo corre en CPU.
- **Red:** router o WiFi propio.
- **Software:**
  - xr_teleoperate ≥ v1.6.
  - teleimager (video).
  - unitree_sdk2 / unitree_sdk2_python.
  - CycloneDDS 0.10.x.
  - MuJoCo más `sim/`.
  - Entorno micromamba `tv` (Python 3.10).
  - **Ubuntu 22.04 en todo.**
- **Incógnitas a cerrar el 1/12:**
  - Variante de brazo (A5 o A7).
  - Modelo de las manos.
  - IP de la PC2.
  - Autonomía de la batería.

### 0.4 Los tres objetivos (cada uno se logra por sí solo)

**O1 – Casco VR (Quest 3S con controles).** Ver en vivo las cámaras del robot y capturar la cabeza, las muñecas y los dedos del operador.

- Qué hace:
  - Conectar el Quest a xr_teleoperate (red y certificados HTTPS).
  - Video con teleimager, midiendo la latencia.
  - Probar los dos modos de captura y recomendar uno:
    - **Seguimiento de manos:** solo con el casco.
    - **Controles:** la posición del control es la muñeca y el gatillo abre y cierra la mano.
  - Asignar un botón para pausar o soltar el control.
- Es responsable del entorno de la PC del CUDAR y de que todo funcione sobre la red, porque O1 es la parte que une todo.
- **Mínimo:** en la simulación, con el Quest real, el operador ve la cámara simulada y sus movimientos llegan al simulador. Además, el procedimiento escrito para el robot real.
- **Ideal:** en el robot real, el operador ve sus cámaras, la latencia queda medida y documentada, y las poses llegan al robot (sin que el brazo tenga que moverse).

**O2 – Brazos y torso.** Controlar del torso para arriba, con precisión y seguridad, con el robot fijo frente a la mesa. Su líder es el referente del robot real: encendido, soporte, debug mode, cable y PC2. Da soporte a O1 y a O3 cuando prueban en el robot.

- Qué hace:
  - Confirmar A5 o A7: articulaciones, rangos y nombres en el SDK.
  - Mandar comandos por DDS en debug mode.
  - Usar la IK de xr_teleoperate, incluida la rotación de la muñeca.
  - Límites de velocidad y de rango, y procedimiento de parada de emergencia.
  - Postura de trabajo frente a la mesa. El torso queda fijo.
- **Mínimo:** en la simulación, los brazos llegan a 3 posiciones alcanzables (por script o grabadas). Se registra la posición pedida y la alcanzada, sin pasar los límites. Además, el procedimiento para el robot real.
- **Ideal:** lo mismo en el robot real, colgado o sentado, a velocidad reducida y con la parada de emergencia probada.

**O3 – Manos.** El líder de O3 tiene que ser el experto del equipo en la mano.

- Qué hace:
  - Identificar el modelo, el SDK o driver y qué permite: dedos individuales, fuerza, tacto.
  - Si el fabricante publica el modelo 3D, armar una simulación solo de la mano. Montarla en el simulador del R1 queda para la integración, aunque mejor si sale en este sprint.
  - Gestos de laboratorio: agarre completo, pinza (pulgar e índice) y soltar.
  - Control de fuerza: encontrar la fuerza mínima que sostiene sin aplastar, con un tubo, un vaso, un gotero o una pelota antiestrés.
  - Límites seguros de fuerza y de posición.
  - Pasar los datos del operador a la mano: los dedos (seguimiento de manos) o el gatillo de 0 a 1 (controles).
  - Adaptar los objetos si el agarre no es confiable (cinta antideslizante, mangos gruesos, soportes, posiciones marcadas). "No es trampa: es diseñar el entorno para el robot." Se coordina con escenografía.
- **Mínimo:** la mano abre y cierra por comando de forma repetible y agarra con al menos 3 niveles de fuerza, en la simulación o en la mano real. Además, documentado qué permite el driver.
- **Ideal:** control dedo por dedo y en pinza, y una tabla de fuerza por objeto. En la mano real, agarra, sostiene y suelta un tubo de ensayo plástico 3 de 5 veces.

**Soporte de red** (tarea de apoyo, a cargo de una persona de sistemas; no es un cuarto objetivo).

- Qué arma:
  - WiFi propio de 5 GHz, sin aislamiento de clientes, con IP fija para la PC y el puerto 8012 abierto. Puede servir el AP del CUDAR si se puede configurar.
  - La PC con IP fija en la red 192.168.123.x.
- **Logrado** cuando:
  - El Quest abre `https://<IP-PC>:8012`.
  - La PC hace ping a la PC2.
  - Todo queda documentado.
- **Plazo:** viernes 4/12.
- No bloquea a nadie: en la simulación todo corre en una sola PC.

### 0.5 Interfaces entre las partes (propuesta, se confirma el 4/12)

| De → A | Qué se pasa | A acordar |
|---|---|---|
| O1 → O2 | Pose (posición y orientación) de cada muñeca y de la cabeza | Unidades, sistema de referencia, frecuencia |
| O1 → O3 | Posición de los dedos y/o gatillo de 0 a 1 | Qué modo se usa y cómo se traduce a apertura y cierre |
| O2/O3 → robot | Comandos a las articulaciones de brazos y manos | Límites de velocidad, rango y fuerza |
| Robot → O1 | Video de las cámaras | Resolución y latencia máxima |

Nadie espera a otro: O2 puede usar `fake_xr.py`, que genera movimientos en el mismo formato que el Quest.

### 0.6 Calendario

| Fecha | Qué pasa |
|---|---|
| Mar 1 – Mié 2 | Entorno base en la PC del CUDAR, guía de arranque escrita, manos y variante de brazo confirmadas |
| Mié 2 – Jue 3 | Cada líder sigue la guía y ve la cadena completa en la simulación |
| **Vie 4/12** | **Reunión 1:** cada parte en la simulación, o qué la bloquea. Se confirman las interfaces |
| Sáb 5/12 | Trabajo en la simulación y preparación del procedimiento para el robot real. Acceso remoto habilitado |
| **Dom 6/12** | **Reunión 2:** estado de cada parte, revisión de los procedimientos y quién necesita ayuda |
| **Lun 7/12** | **Entrega de las 3 partes.** Pruebas en el robot real según el procedimiento |

El robot real se prueba en días hábiles; el fin de semana probablemente no hay acceso.

### 0.7 Reglas no negociables

- **Seguridad:**
  - Nadie prende el robot solo. Siempre hay una segunda persona con la parada de emergencia y sin otra tarea.
  - Primero se prueba en la simulación.
  - En el robot real: colgado o sentado, velocidad reducida y límites activos.
  - **El robot real nunca se mueve de forma remota.** El acceso remoto es solo a la PC.
  - **No se actualiza el firmware durante el sprint.**
- **Forma de trabajo:**
  - Se prepara en casa y se va al CUDAR con un procedimiento escrito.
  - La PC del CUDAR es compartida: el entorno base no se toca sin avisar, y cada uno trabaja en su carpeta o rama.
  - Todo el código va al repositorio común.
- **Comunicación:**
  - Si alguien está bloqueado más de medio día, avisa en el grupo.
  - Cada objetivo tiene un archivo de documentación que se actualiza el mismo día: comandos exactos, qué funcionó, qué no y por qué.
  - **Cada uno le pide a su agente de IA que mantenga esa documentación al día**, de modo que otra persona pueda retomar el trabajo desde ese punto.

### 0.8 Entregables al 7/12 (por líder)

- [ ] La parte funcionando según el criterio, mínimo o ideal.
- [ ] El código en el repositorio común.
- [ ] Un video corto de la prueba.
- [ ] La documentación al día.
- [ ] Si no llegó al robot real: el procedimiento escrito, con comandos, IP, variante de brazo, modelo de mano, chequeo de seguridad y pasos en orden.

### 0.9 Pendientes a definir entre todos

- **Pausa y pérdida de seguimiento:**
  - Si el casco deja de ver las manos o se corta la conexión, el robot se queda quieto.
  - El control se retoma con una acción explícita del operador.
  - Es distinto de la parada de emergencia.
  - Se define en la integración y se prueba primero en la simulación.
- **Repositorio del proyecto:** crearlo, o pedírselo al Guille, con `sim/` como base.
- **Robot sin cable:** en el sprint se usa cable. Para la demo se puede evaluar un enlace inalámbrico o correr la teleoperación en la PC2. Lo evalúan el soporte de red y O2.

### 0.10 Lo que viene (la semana del 8/12)

1. Integración en la simulación: el casco mueve los brazos y las manos del robot simulado.
2. Integración en el robot real, con video en vivo.
3. Hacia la demo del laboratorio: tomar un tubo, dejarlo en una gradilla y verter líquido, practicado hasta que salga de forma confiable.

---

## 1. Quién y para qué

- **Equipo:** el proyecto es del **CUDAR** (Centro Universitario de Automatización y Robótica, UTN Facultad Regional Córdoba, Argentina).
  - **Bruno**, ingeniero electrónico e investigador del CUDAR, armó el plan y coordina.
  - **Anabella**, estudiante de Ingeniería en Sistemas de Información, se suma al equipo. Es quien va a usar esta IA.
- **Robot:** un **Unitree R1 EDU con manos articuladas**. Falta confirmar la versión exacta (U1 a U6; se sospecha U3 a U6). La versión define qué manos tiene y si traen sensores táctiles.
- **Objetivo:** una **presentación pública ante el gobernador y el intendente de Córdoba**. El robot tiene que hacer algo **útil y con impacto**, no solo bailar, y mostrar tecnología de punta.
- **Condiciones:**
  - No hace falta autonomía total.
  - No es para un organismo ni una empresa externa. Es un proyecto propio del CUDAR.
  - **No hay fecha.** Se presenta cuando esté listo, con un roadmap por hitos. La fecha se fija recién al pasar el último hito (H6).
- **Ideas descartadas:** robot anfitrión o guía (demasiado trivial), limpieza del cartel, agarre asistido (opción "B2").

## 2. Dirección elegida

**Un laboratorio químico y biológico teleoperado con realidad virtual.**

Un operador, sentado en **otra habitación** con un casco de VR, ve en tiempo real y en estéreo lo que ven las cámaras del robot. Mueve los brazos y las manos del R1 con sus propios brazos y manos (seguimiento de manos) y manipula frascos y tubos. Nadie queda expuesto al riesgo. El mensaje: "sacar a una persona de un entorno peligroso sin quitarle el control".

- **Nada tóxico en la demo:** se usan sustitutos (agua con colorante, hielo seco que genera CO₂ real, tubos rotulados). Los químicos reales quedan para una etapa posterior.
- **Honestidad en el acto:** se muestra abiertamente qué hace el operador y qué hace el robot solo.
- **Simulación primero:** todo se prueba en el gemelo digital antes de tocar el robot. El robot no se muestra fuera del CUDAR hasta el evento.

**Extras evaluados (con su código en las conversaciones):**
- **B1:** realidad aumentada con información de cada reactivo (nombre, pictograma GHS, tipo de riesgo) sobre la imagen del casco.
- **B3:** háptica, vibración en la mano del operador al tocar o agarrar. Es una pista opcional y paralela.
- **B4:** sensores en el robot: CO₂ (imprescindible) y cámara térmica (si llegamos).
- **B5:** de teleoperado a autónomo. Las demostraciones teleoperadas se graban en formato LeRobot y se usan para entrenar subtareas (por ejemplo, ACT).
- **Órdenes por voz** para disparar esas subtareas autónomas.
- **Gemelo digital / simulación:** obligatorio antes de usar el robot real.

**Lo que se garantiza:** el operador remoto ve por los ojos del robot, manipula frascos y tubos, y recibe en el casco la información aumentada de cada reactivo y la lectura real de CO₂.
**Lo que se suma si hay tiempo:** delegar por voz subtareas aprendidas, la cámara térmica y la háptica.

## 3. Paper base y bloqueante principal

- **Paper de referencia** (en el repositorio como `2610.00718v1.pdf`): *Toward Humanoid Robots in Construction*, de Ali Pour y otros (UC Irvine y Genova Construction), arXiv 2610.00718, septiembre de 2026.
  - Un operador sentado teleopera un **Unitree G1** en una obra con un **Meta Quest 3** (visión estéreo).
  - Una **ZED Mini** va sobre un cuello de 2 grados de libertad que sigue la cabeza del operador. El video viaja por WebRTC.
  - Brazos y manos se controlan con **xr_teleoperate** de Unitree. Usa manos Inspire de cinco dedos con sensores táctiles.
  - Para caminar usa **pedales GLYDR**. La locomoción corre con NVIDIA **GR00T Whole Body Control**.
  - Todo se graba en **LeRobot**: video, tacto, estados y acciones.
  - Resultados (dos operadores, 20 intentos por tarea):
    - Llevar una herramienta: 100 % de éxito, 72 s el robot contra 4 s una persona.
    - Pintar con rodillo: 80 % de éxito, 149 s contra 47 s.
    - El robot es entre 3 y 18 veces más lento que una persona.
  - Fallas principales: agarre inestable y motores que se recalientan en sesiones largas. El operador con experiencia en VR fue más rápido.
- ⚠️ **Superado por el sprint:** xr_teleoperate **sí soporta el R1 desde la v1.6** (`--arm R1_A5` o `R1_A7`). Lo que sigue es el razonamiento original del roadmap. El riesgo ahora pasa a ser hacerlo andar con nuestro R1 (debug mode, variante de brazo, manos), no portarlo desde cero.
- **Bloqueante (original):** el xr_teleoperate oficial **no soporta el R1** (sí soporta G1, H1, H1_2 y H2). **Hay que portarlo.** Es el riesgo número uno, con probabilidad y impacto altos.
- **Plan B:** brazos réplica tipo **GELLO** (motores Dynamixel más impresión 3D, unos USD 300 a 600 por brazo).
- En el laboratorio hay poco desplazamiento, así que los pedales quedan fuera del alcance. La caminata se hace con el control de locomoción nativo de Unitree, por joystick o con un recorrido predefinido.

## 4. Alcance en tres niveles

Regla: **lo de abajo nunca pone en riesgo lo de arriba.**

| Pieza | Prioridad | Qué incluye |
|---|---|---|
| Simulación y gemelo digital | Imprescindible | R1 y laboratorio en Isaac Lab, casco conectado a la simulación, gemelo sincronizado con el robot real |
| Teleoperación con casco | Imprescindible | Video estéreo al casco; brazos y manos siguen al operador |
| Caminata hasta la mesada | Imprescindible | Locomoción nativa de Unitree, con joystick o recorrido predefinido |
| Realidad aumentada básica | Imprescindible | Nombre, pictograma de peligro y tipo de riesgo sobre cada frasco o tubo |
| Sensor de CO₂ en el casco | Imprescindible | Medición real con hielo seco y alerta visible para el operador |
| Una o dos habilidades autónomas | Muy deseable, **lo primero de este nivel** | Aprendidas por demostración, por ejemplo llevar tubos a la bandeja de bioseguridad. Si H2 se pasa a tiempo, la de los tubos pasa a ser compromiso |
| Órdenes por voz | Muy deseable | El micrófono del casco dispara las habilidades. **Si la voz falla, un botón dispara la misma habilidad** |
| Cámara térmica | Si llegamos | Temperatura de los recipientes superpuesta en el casco |
| Háptica | Si llegamos | Vibración en la mano al tocar o agarrar |
| Supervisión (nivel 3) | Si llegamos | El robot encadena varias habilidades y el operador solo vigila |

**Fuera de alcance por ahora:** químicos reales, autonomía total, teleoperación por internet desde otra ciudad, caminata teleoperada con pedales y simulación física de líquidos.

## 5. Arquitectura

Son cuatro bloques en una **red local aislada, sin internet** (router WiFi 6 dedicado más cable):

1. **Sala del operador:** casco de VR, PC con RTX 5070 Ti, micrófono y, opcionalmente, vibradores en la mano.
2. **Laboratorio:** el R1 EDU con manos articuladas, un sensor de CO₂ (ESP32 más sensor NDIR) montado en el robot y, si se llega, una cámara térmica.
3. **Simulación y gemelo digital:** el R1 y el laboratorio en Isaac Lab. **Expone la misma interfaz que el robot real.** Así el casco, la realidad aumentada, la voz y las habilidades se desarrollan contra el gemelo y después se conectan al R1 sin cambios. Esto permite que casi nadie necesite el robot para avanzar y que los grupos trabajen en paralelo.
4. **Pantalla del evento:** muestra la vista del casco, al operador y al gemelo.

**Decisión para el día del evento:** la PC con GPU **solo teleopera**. El gemelo se muestra en un **visor liviano** (Foxglove o RViz) en una PC de escenario aparte, no en Isaac Sim.

## 6. Hardware

| Elemento | Estado | Notas |
|---|---|---|
| Unitree R1 EDU con manos articuladas | Disponible | Confirmar versión (U3 a U6): define manos, tacto y háptica |
| PC con RTX 5070 Ti (16 GB) | Disponible | Se recomiendan 64 GB de RAM y Ubuntu. Conviene una segunda PC |
| Casco de VR | Disponible, **modelo a confirmar** | Soportados por xr_teleoperate: Meta Quest 3, Apple Vision Pro, PICO 4 Ultra |
| Cámara estéreo (ZED Mini o similar) | A evaluar | Solo si la cámara de la cabeza del R1 no alcanza |
| Router WiFi 6, switch y cables | A comprar | Sin internet |
| Sensor de CO₂ NDIR más ESP32 | A comprar | En el robot, envía por WiFi |
| Cámara térmica compacta | A comprar | Prioridad baja |
| Háptica (vibradores más ESP32, o guante comercial) | A comprar | Prioridad baja |
| Pórtico o soporte de suspensión | A fabricar | Sostiene al robot en las pruebas para evitar caídas |
| Brazos réplica GELLO | Contingencia | Solo si se llega al punto de corte de F2 |
| Batería de repuesto | A comprar | Consultar al distribuidor |
| Escenografía de laboratorio | A comprar | Mesada, armario, bandejas, frascos plásticos con asa, tubos, señalética, hielo seco |
| Pantalla grande y PC de escenario | Para el evento | El gemelo va en un visor liviano |

## 7. Software (todo open source, todo local)

> ⚠️ **En el sprint actual:**
> - Simulador: MuJoCo con `sim/` en lugar de Isaac.
> - Sin ROS 2: se usa DDS directo con CycloneDDS 0.10.x.
> - xr_teleoperate ≥ v1.6, más teleimager para el video.
> - Entorno micromamba `tv`.
>
> La tabla de abajo es la del roadmap completo.

- **Base:** Ubuntu 22.04, ROS 2 Humble, Docker y Python. Los contenedores son iguales en todas las PCs.
- **Control del robot:** unitree_sdk2 y unitree_ros2. **El firmware y la versión del SDK quedan congelados desde H2.**
- **Teleoperación:** xr_teleoperate portado al R1, WebRTC, Pinocchio para la cinemática inversa y dex-retargeting para las manos.
- **Simulación:** Isaac Sim más Isaac Lab y unitree_sim_isaaclab. MuJoCo queda como alternativa liviana. El modelo URDF/MJCF del R1 lo provee Unitree.
- **Gemelo digital:** Isaac Sim recibe el estado de las articulaciones por ROS 2. En el evento se usa Foxglove o RViz.
- **Realidad aumentada:** una capa WebXR sobre la vista del casco, con marcadores QR o AprilTag en los frascos (más confiables en vivo). La detección con YOLO queda como mejora.
- **Sensores:** ESP32 con micro-ROS o MQTT. Publican tópicos de ROS 2.
- **Háptica:** ESP32 con motores vibradores, o el SDK del guante elegido. Se alimenta de los sensores táctiles o de la corriente de los motores.
- **Aprendizaje:** LeRobot (ACT, Diffusion Policy) y unitree_IL_lerobot. Opcionalmente GR00T o π0 ajustados con LoRA.
- **Voz:** faster-whisper local; reglas o un modelo de lenguaje chico y local para interpretar la orden; Piper para las confirmaciones habladas. Vocabulario acotado y sin internet.
- **Gestión:** Git privado, tablero de tareas, TensorBoard o Weights & Biases, y almacenamiento propio. Ningún video del robot va a servicios públicos.

## 8. Equipo (9 a 13 personas)

| Grupo | Personas | Responsabilidad |
|---|---|---|
| Coordinación | 1–2 | Plan, hitos, compras, confidencialidad, relación con la dirección y con quien organiza el acto |
| G1 Simulación y gemelo | 2–3 | Modelo del R1 y del laboratorio, entornos, casco conectado a la simulación, gemelo en pantalla |
| **G2 Teleoperación y control (camino crítico)** | 2–3 | Portar xr_teleoperate, cinemática inversa, manos, video, red, locomoción, seguridad |
| G3 Percepción, AR y sensores | 2–3 | Capa AR, identificación de frascos, CO₂, cámara térmica, háptica |
| G4 Autonomía y voz | 2 | Demostraciones, entrenamiento, voz, orquestación. Arranca tarde: mientras tanto apoya a G1 |
| Escenografía y evento | 1–2, parcial | Laboratorio de utilería, guion, logística. Puede sumarse alguien de Química |

**Roles con nombre y apellido:**
- Líder técnico o integrador.
- Responsable de seguridad del robot (tiene la parada de emergencia).
- **Dos operadores**, titular y suplente, del G2. Entrenan desde F1 y son las caras del acto.
- Responsable de datos.

Si son 5 o 6 personas, se fusionan G1 y G4 y se dejan fuera la háptica y la térmica.

## 9. Roadmap: fases F0–F6 e hitos H0–H6

Ritmo: ciclos de 2 semanas, una reunión semanal de 45 minutos y una demo interna por ciclo ("lo que anda, no lo que casi anda"). Cada hito se revisa con la dirección del CUDAR.

| Fase | Entregables | Grupos | Esfuerzo |
|---|---|---|---|
| **F0** Relevamiento y factibilidad | Inventario, entorno, repositorios, protocolo de seguridad, acuerdo de confidencialidad y **prueba de factibilidad de 2 semanas**: un brazo del R1 real, colgado del pórtico, sigue la mano del casco con unitree_sdk2 y una cinemática inversa simple | Todos | Corto a medio |
| F1 Simulación base | R1 y laboratorio en Isaac Lab, casco conectado, primeras demos simuladas | G1, G4 | Medio |
| **F2** Teleoperación en el robot real | xr_teleoperate portado, video, manos, red aislada. **Punto de corte:** si en los ciclos acordados en H0 no hay brazos y manos estables, se pasa a **GELLO** | G2 | Largo |
| F3 Teleoperación aumentada | Etiquetas AR; CO₂ y térmica integrados | G3 | Medio |
| F4 Autonomía y voz | Dataset, una o dos habilidades, voz | G4 con G1 y G2 | Largo |
| F5 Integración y guion | Escenografía, guion de cinco actos, pantalla con tres vistas | Todos | Medio |
| F6 Validación y evento | 20 corridas, plan B ensayado, checklist del día | Todos | Medio |
| **Hx** Háptica (opcional) | Vibración ante el contacto. Pista paralela a F3 y F4, no bloquea nada | G3 | Corto |

**Criterios de salida numéricos:**

| Hito | Criterio |
|---|---|
| H0 | La prueba de factibilidad anda; Docker se reproduce en 2 máquinas; versión del R1 y modelo de casco confirmados; compras imprescindibles pedidas; punto de corte de F2 acordado |
| H1 | En la simulación, con el casco, el operador toma un tubo y lo deja en la bandeja 8 de 10 veces |
| **H2** | El R1 real sigue al operador 10 minutos sin parada de emergencia; **retardo de imagen menor a 200 ms**; 8 de 10 traslados de un frasco con asa |
| H3 | Todos los frascos marcados se rotulan bien a 1,5 m; la alerta de CO₂ aparece en menos de 15 s ante hielo seco |
| H4 | Una habilidad autónoma con 8 de 10 éxitos en el robot real; la voz se reconoce 19 de 20 veces con ruido de sala |
| H5 | El guion completo sale 3 veces seguidas en 5 minutos o menos |
| **H6** | De 20 corridas seguidas, **al menos 18 sin intervención** no planificada, ninguna con caída ni parada de emergencia; plan B ensayado al menos 2 veces. **Recién ahí se fija la fecha** |
| Háptica | Vibración perceptible en menos de 100 ms; si no se logra, sale del alcance |

**Si H4 no se alcanza, la demo sigue con la base imprescindible.** La autonomía no frena la fecha.

**Cuello de botella: H2.** Mientras G2 porta la teleoperación, los demás grupos avanzan contra la simulación.

**Estimación:** 8 a 12 personas, 10 a 15 h por semana, 6 a 9 meses. Son entre 2.000 y 7.000 horas-persona, un rango demasiado amplio. Se ajusta al cerrar F0:

- Horas disponibles = personas × horas por semana × semanas, menos un 25 % por exámenes.
- Si no entra, se recorta el nivel "si llegamos", nunca los ensayos de F6.

## 10. Seguridad y confidencialidad

- **Pruebas con el robot real:**
  - Siempre dos personas presentes, una con la parada de emergencia.
  - El robot va colgado del pórtico en toda prueba nueva.
  - Perímetro marcado; nadie adentro mientras el robot se mueve.
  - Registro de la temperatura de los motores y de los incidentes.
  - Firmware congelado desde H2.
- **Confidencialidad:**
  - Acuerdo de confidencialidad firmado.
  - Sala con acceso restringido.
  - Prohibido publicar fotos o videos.
  - Nombre en clave del proyecto.
  - Red aislada, para que los datos no salgan a la nube del fabricante.

## 11. Riesgos principales

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| xr_teleoperate no soporta el R1 | Alta | Alto | Factibilidad en F0, consulta a Unitree, punto de corte, GELLO presupuestado |
| Menos grados de libertad en los brazos del R1 dificultan trasvasar | Media | Medio | Objetos diseñados para el robot: asas, embudos grandes, inclinaciones simples |
| Agarres inestables | Alta | Medio | Frascos plásticos con asa, práctica de los operadores |
| Recalentamiento de motores | Media | Medio | Demo de 5 minutos como máximo, pausas, monitoreo |
| Caída del robot | Media | Alto | Pórtico, parada de emergencia, protocolo |
| Diferencias entre simulación y robot real | Alta | Medio | Calibrar; reentrenar con datos reales |
| Red saturada en el evento | Media | Alto | Router propio, cable, prueba en el lugar |
| Un solo operador | Media | Alto | Dos operadores desde F1 |
| Hielo seco en una sala con público | Media | Alto | Poca cantidad, ventilación, medir el CO₂ ambiente, una persona responsable |
| Una sola PC con GPU | Media | Alto | En el evento solo teleopera; el gemelo va en un visor liviano |
| Presión para fijar fecha antes de H6 | Media | Alto | Respuesta acordada con la dirección desde el inicio |
| Iluminación del lugar | Media | Medio | Ensayar con la luz real; marcadores de alto contraste |
| Mareo del operador | Media | Medio | Sesiones cortas, bajo retardo, suplente |
| Una actualización de firmware rompe el SDK | Media | Medio | Congelar versiones desde H2 |
| Filtración, exámenes, R1 sin tacto, datos a la nube | Variable | Medio o bajo | Acuerdo de confidencialidad, suplentes, háptica por corriente, red aislada |

## 12. Presupuesto orientativo (USD, precios internacionales aproximados)

- **Imprescindible:** unos USD 1.000 a 2.000.
  - Router: 150 a 300.
  - CO₂ y ESP32: 50 a 100.
  - Pórtico: 200 a 600.
  - Escenografía y hielo seco: 300 a 800.
- **Alcance completo:** USD 3.000 a 5.000, sin contar la segunda PC (1.500 a 2.500).
- **Reserva GELLO:** USD 600 a 1.200 para dos brazos. Solo se gasta si falla la teleoperación con casco.
- **Otros:** cámara estéreo 400 a 500; térmica 60 a 350; háptica 50 a 600; GPU en la nube 100 a 500.
- En Argentina hay que sumar impuestos e importación. Lo que tiene plazo de importación (router, CO₂, materiales del pórtico) conviene pedirlo apenas haya presupuesto.

## 13. Decisiones pendientes

- **Bloquean la técnica (cerrar en la primera semana):**
  1. Versión exacta del R1 EDU: tipo de mano y sensores táctiles.
  2. Consulta a Unitree o al distribuidor sobre soporte del R1 en xr_teleoperate.
  3. Modelo exacto del casco.
- **Bloquean la planificación:**
  - Cuántas personas se suman y con cuántas horas cada una.
  - Quién coordina y quién es líder técnico.
  - Presupuesto y vía de compras.
  - Acuerdo de confidencialidad.
  - Sala cerrada (la prueba de F0 ya la necesita).
- **Pueden esperar hasta antes de F5:**
  - Lugar del evento (interior o exterior, pantalla, red, iluminación).
  - Qué responder si piden fecha antes de H6.

## 14. Síntesis de los papers leídos

- **Toward Humanoid Robots in Construction** (2610.00718): ver la sección 3. Es el plano de la arquitectura.
- **Open-TeleVision** (2407.01512, UCSD y MIT):
  - Un Apple Vision Pro con estéreo y cámara que sigue la cabeza (ZED Mini sobre un gimbal de dos Dynamixel), en un H1 con manos Inspire.
  - Pinocchio para la cinemática inversa y dex-retargeting para las manos; corre a 60 Hz.
  - Con estéreo las tareas son cerca de un tercio más rápidas que en mono.
  - ACT con 10 a 20 demostraciones logra entre 88 y 92 % de éxito.
  - Es la base técnica de xr_teleoperate.
- **Bunny-VisionPro** (2407.03162):
  - Háptica barata: sensores FSR en las yemas del robot y vibradores de unos USD 1,2 en dediles, controlados por Arduino con PWM.
  - La háptica mantuvo o mejoró el éxito en 9 de 10 comparaciones.
  - Sirve al operador; como entrada de la política no ayudó.
  - Algunas cifras se leyeron parcialmente: conviene verificarlas.
- **ACT / ALOHA** (2304.13705) y **Mobile ALOHA** (2401.02117):
  - Action chunking (bloques de 100 acciones), ensamblado temporal y CVAE.
  - Unas 50 demostraciones por subtarea alcanzan.
  - No hay que quitar el chunking ni el CVAE, porque sin ellos el éxito se desploma.
  - Hay que grabar como acción lo que manda el operador.
  - ACT ya viene implementado en LeRobot.
  - Para la demo: una sola subtarea corta y precisa autónoma.
- **Labimus** (2606.31037):
  - Benchmark en Isaac Sim de humanoides con manos diestras en un laboratorio de química, con más de 30 objetos (balanza, pipetas, vasos de precipitado…).
  - El éxito es bajo incluso en simulación (presionar tara: entre 0 y 2 %).
  - Respalda que la demo en vivo sea teleoperada y que no se prometa más de una subtarea autónoma.
  - No tiene líquidos: esa parte del gemelo hay que modelarla.
  - Es la referencia para el gemelo digital.
- **GELLO:** brazos réplica de bajo costo (plan B).
- **Otras referencias por fase:**
  - Simulación: Isaac Lab, unitree_sim_isaaclab, GR00T WholeBodyControl, SONIC_R1, MuJoCo Playground.
  - Teleoperación: XRoboToolkit, AnyTeleop.
  - Realidad aumentada: VAM-HRI survey.
  - Autonomía: Diffusion Policy, DexMimicGen, SayCan, π0, GR00T N1.
  - Laboratorio: Rise of the Robochemist, A mobile robotic chemist, Robotics in COVID-19.
  - Hardware: Unitree R1, R1 EDU U1 a U6 (RBTX).

**Orden de trabajo que sale de los papers:**
1. Gemelo del laboratorio al estilo Labimus, más agua.
2. Video estéreo con cabeza activa.
3. Portar xr_teleoperate (primero en el gemelo).
4. Háptica barata.
5. Grabar en LeRobot y entrenar ACT con unas 50 demos de una subtarea.
6. Ensayar la demo fija hasta que salga siempre.

## 15. Historia de las decisiones (cómo se llegó al plan actual)

1. Se exploraron usos del R1. Se descartaron el anfitrión, la limpieza del cartel y el agarre asistido, y se eligió el laboratorio teleoperado con VR más extras (B1, B3, B4, B5, voz, gemelo obligatorio).
2. Se armó el roadmap v1 (29 de noviembre de 2026) con 8 fases, F0–F7 e hitos H0–H7, con la háptica como F4. Ese es el `.docx` exportado del repositorio, que **quedó desactualizado**.
3. Un análisis crítico (`analisis-roadmap.html`) encontró seis problemas:
   1. H2 se descubría tarde.
   2. Los hitos no tenían números.
   3. El objetivo prometía más que el alcance mínimo.
   4. La háptica iba antes que la autonomía.
   5. La estimación de horas variaba por un factor de 3,4.
   6. El día del evento no figuraba como riesgo.
4. Se aplicaron las correcciones al roadmap vivo (versión actual):
   - Prueba de factibilidad de 2 semanas en F0.
   - Punto de corte en F2 hacia GELLO, que queda presupuestado.
   - Criterios numéricos por hito. El retardo quedó en menos de 200 ms (el análisis proponía 150 ms) y la alerta de CO₂ en menos de 15 s (proponía 5 s).
   - Objetivo reescrito en dos niveles: lo garantizado y lo que se suma.
   - La háptica pasó a ser una pista paralela opcional (Hx), y las fases se renumeraron a F0–F6 y H0–H6.
   - La autonomía quedó primera de "muy deseable", con botón de respaldo si falla la voz.
   - Se sumaron los riesgos del evento (hielo seco, una sola PC, presión por la fecha, luz, mareo, firmware).
   - En el evento la PC con GPU solo teleopera y el gemelo va en un visor liviano.
   - Firmware congelado desde H2.
   - Fórmula de ajuste de horas en F0.
5. Se hizo un resumen visual del proyecto (`resumen-proyecto.html`) y una síntesis de papers (`sintesis-papers.html`).

## 16. Archivos y dónde vive cada cosa

- **Sprint Teleoperación R1 – Objetivos al 7/12** (`.docx`, 30/11/2026): el plan de trabajo vigente (sección 0). Todavía no está en el repositorio.
- **Roadmap vivo (visión completa a largo plazo):** Claude Doc https://claude.ai/artifact/M2Hrf3j7pysFizJGhT32p4. Se actualiza ese documento; no se crea otro.
- Repositorio GitHub `brunoide7/humanoider1`:
  - `CLAUDE.md`: contexto corto.
  - `2610.00718v1.pdf`: paper base.
  - `Roadmap Humanoide R1 – CUDAR.docx`: exportación vieja, versión F0–F7.
  - `resumen-proyecto.html`: resumen visual para presentar la idea.
  - `analisis-roadmap.html`: análisis crítico del roadmap v1.
  - `sintesis-papers.html`: síntesis de los cinco papers.

## 17. Próximos pasos inmediatos

> ⚠️ **Hoy los próximos pasos son los del sprint (sección 0):** entrega de O1, O2 y O3 el 7/12 y la integración la semana siguiente. La lista de abajo es la del roadmap original. La consulta a Unitree por el soporte del R1 ya se resolvió (v1.6), y el casco ya está confirmado (Quest 3S).

1. Escribir a Unitree o al distribuidor por el soporte del R1 en xr_teleoperate y confirmar la versión del robot (U3 a U6, manos, tacto).
2. Confirmar el modelo del casco.
3. Pedir las compras imprescindibles con plazo de importación: router, CO₂ más ESP32, materiales del pórtico.
4. Conseguir la sala cerrada y el pórtico, y arrancar la prueba de factibilidad de F0: un brazo real siguiendo al casco.
5. Definir el equipo (personas y horas), el coordinador, el líder técnico, los dos operadores y el acuerdo de confidencialidad.
6. Acordar el punto de corte de F2 y ajustar los criterios de los hitos en H0.

## 18. Cómo ayudar a Anabella

- Escribir en **español rioplatense**.
- **Su perfil:** estudiante de Ingeniería en Sistemas. Es fuerte en programación, Linux, redes, bases de datos y documentación. La robótica, el control y la electrónica pueden ser nuevos para ella: hay que explicar esos conceptos con analogías de software la primera vez que aparecen (ver el glosario), sin simplificar de más.
- **Su rol en el sprint** todavía no está definido en este documento. Puede ser líder de O1, O2 u O3, o el **soporte de red**, que pide "una persona de sistemas". Conviene preguntarle cuál le tocó y enfocar la ayuda ahí.
- **Ser concreto:** comandos exactos para Ubuntu 22.04, IPs, puertos, versiones y pasos en orden.
- **Recordarle las reglas de seguridad** (sección 0.7) cada vez que algo toque el robot real:
  - nunca sola;
  - siempre primero en la simulación;
  - nunca mover el robot de forma remota;
  - no actualizar el firmware;
  - backup antes de tocar la PC2.
- **Ayudarla a mantener la documentación de su objetivo** el mismo día, como pide el sprint: comandos exactos, qué funcionó, qué no y por qué. Tiene que servir para que otra persona retome el trabajo desde ese punto.
- **Confidencialidad:** no publicar fotos, videos ni detalles del proyecto en servicios públicos.
- Ante dudas de alcance o decisiones de diseño, sugerirle consultarlo con Bruno o con el líder del objetivo, en lugar de decidir por su cuenta.

## 19. Glosario para alguien que viene de sistemas

| Término | Qué es (en criollo) |
|---|---|
| **Teleoperación** | Controlar el robot a distancia en tiempo real: el robot copia los movimientos del operador |
| **Grados de libertad (DoF) / articulación** | Cada motor que puede girar es una articulación. La cantidad de articulaciones independientes son los grados de libertad |
| **Cinemática inversa (IK)** | Le das el *dónde* (la posición y orientación de la mano) y calcula el *cómo* (el ángulo de cada motor del brazo). Es como resolver un sistema de ecuaciones en cada ciclo |
| **Retargeting de manos** | Traducir los dedos humanos a una mano robótica con otra forma y otra cantidad de articulaciones. Es un "mapeo de esquemas" entre dos modelos distintos |
| **Pose** | Posición (x, y, z) más orientación (rotación) de algo en el espacio |
| **Sistema de referencia** | Dónde está el (0,0,0) y hacia dónde apuntan los ejes. Si dos partes no lo acuerdan, el brazo va a cualquier lado |
| **Ganancias (Kp, Kd)** | Qué tan "fuerte" o "blando" corrige un motor el error de posición. Con ganancias altas en el robot real, el robot da movimientos bruscos; por eso se empieza con ganancias bajas |
| **Debug mode** | Modo del R1 en el que se apaga su control de equilibrio y la PC manda directo a cada motor. Sin equilibrio, el robot va colgado o sentado |
| **DDS / CycloneDDS** | Middleware publicador-suscriptor (pub/sub) por la red, parecido a MQTT pero en tiempo real y sin broker. Así se habla con el robot |
| **unitree_sdk2** | La librería de Unitree para mandar comandos y leer el estado del robot vía DDS |
| **ROS 2** | Framework de robótica que también usa DDS. **En el sprint no hace falta** |
| **xr_teleoperate** | Software open source de Unitree que une el casco, la IK, el retargeting y el video. Es la base de todo el sprint |
| **teleimager** | Componente que manda el video de las cámaras del robot al casco |
| **WebXR** | API del navegador para realidad virtual y aumentada. El Quest abre una página HTTPS en la PC (puerto 8012); por eso hacen falta certificados |
| **Hand tracking vs. controles** | Dos modos de captura del Quest: las cámaras del casco siguen los dedos, o bien se usan los joysticks (la posición del control es la muñeca y el gatillo cierra la mano) |
| **Latencia** | Tiempo entre que pasa algo y se ve en el casco. Más de unos 200 ms marea y dificulta operar |
| **MuJoCo** | Simulador de física. Con `sim/` hace de "robot falso" que habla igual que el real, como un *mock* de un servicio |
| **fake_xr.py** | Un "casco falso" que genera movimientos de manos para probar sin el Quest. También es un *mock* |
| **Gemelo digital** | Copia virtual del robot que se mueve sincronizada con el real |
| **Parada de emergencia (E-stop)** | Botón físico que corta el movimiento. Siempre en la mano de una segunda persona |
| **PC1 / PC2 del robot** | La PC1 controla los motores (cerrada, no se toca). La PC2 es una Jetson con Ubuntu para desarrollo, donde están las cámaras y corre el servidor de video |
| **Jetson** | Computadora embebida de NVIDIA con GPU, pensada para IA en el borde |
| **micromamba / entorno `tv`** | Gestor de entornos de Python, como conda pero liviano. `tv` es el entorno común del equipo (Python 3.10) |
| **LeRobot / ACT** | Librería y algoritmo para que el robot aprenda tareas a partir de demostraciones teleoperadas. Queda para más adelante, no es del sprint |
