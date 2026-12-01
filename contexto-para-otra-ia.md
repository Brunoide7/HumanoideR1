# Contexto completo: Proyecto Humanoide R1 – CUDAR (UTN Córdoba)

> Documento para darle contexto a una IA que no conoce el proyecto. Estado al 1 de diciembre de 2026. Fuente: el roadmap vivo (Claude Doc, revisión 16), los documentos de apoyo del repositorio y las decisiones tomadas en conversaciones anteriores.

---

## 1. Quién y para qué

- **Quién pide ayuda:** Bruno, ingeniero electrónico. Hace un doctorado en Ingeniería (mención Sistemas de Información) con tesis sobre IA en el borde (edge AI). Trabaja en el **CUDAR** (Centro Universitario de Automatización y Robótica, UTN Facultad Regional Córdoba, Argentina). Es docente del curso "ROS 2 y Navegación Autónoma" en Fundación Fulgor. Le interesan la IA y la robótica.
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
- **Bloqueante:** el xr_teleoperate oficial **no soporta el R1** (sí soporta G1, H1, H1_2 y H2). **Hay que portarlo.** Es el riesgo número uno, con probabilidad y impacto altos.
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

- **Roadmap vivo (fuente de verdad):** Claude Doc https://claude.ai/artifact/M2Hrf3j7pysFizJGhT32p4. Se actualiza ese documento; no se crea otro.
- Repositorio GitHub `brunoide7/humanoider1`:
  - `CLAUDE.md`: contexto corto.
  - `2610.00718v1.pdf`: paper base.
  - `Roadmap Humanoide R1 – CUDAR.docx`: exportación vieja, versión F0–F7.
  - `resumen-proyecto.html`: resumen visual para presentar la idea.
  - `analisis-roadmap.html`: análisis crítico del roadmap v1.
  - `sintesis-papers.html`: síntesis de los cinco papers.

## 17. Próximos pasos inmediatos

1. Escribir a Unitree o al distribuidor por el soporte del R1 en xr_teleoperate y confirmar la versión del robot (U3 a U6, manos, tacto).
2. Confirmar el modelo del casco.
3. Pedir las compras imprescindibles con plazo de importación: router, CO₂ más ESP32, materiales del pórtico.
4. Conseguir la sala cerrada y el pórtico, y arrancar la prueba de factibilidad de F0: un brazo real siguiendo al casco.
5. Definir el equipo (personas y horas), el coordinador, el líder técnico, los dos operadores y el acuerdo de confidencialidad.
6. Acordar el punto de corte de F2 y ajustar los criterios de los hitos en H0.

## 18. Preferencias para responderle a Bruno

- Escribir en español rioplatense, con nivel técnico alto: es ingeniero electrónico, doctorando en IA en el borde y docente de ROS 2.
- Ser concreto: números, umbrales y nombres de herramientas.
- Mantener el roadmap como plan vivo en el Claude Doc indicado.
