# Búsqueda de aplicación para el Unitree R1 EDU – Resumen de la conversación

> Documento pensado para pasárselo a otra IA y explorar más alternativas.
> Fecha: 30/11/2026.

## 1. Contexto

- **Equipo:** Centro Universitario de Automatización y Robótica (CUDAR), UTN Córdoba, Argentina.
- **Quién pregunta:** ingeniero electrónico, doctorando en Ingeniería (Sistemas de Información) con tesis en **IA en el borde (Edge AI)**. Docente de ROS 2 y Navegación Autónoma. Le interesan la IA y la robótica.
- **Robot:** Unitree **R1 EDU** con manos articuladas.
- **Plan original:** presentación pública ante autoridades con un laboratorio químico y biológico teleoperado con realidad virtual (casco Quest 3), más extras: realidad aumentada, háptica, sensores de gases y térmica, paso de teleoperado a autónomo con LeRobot, voz y gemelo digital.
- **Cambio de enfoque:** el usuario pidió **olvidar la presentación y a las autoridades**. Ahora busca una **aplicación útil e impactante en sí misma** que **aproveche el humanoide completo** (caminar, dos manos, cuerpo y comunicación), no algo que resuelva mejor una máquina más simple.

## 2. Datos del R1 EDU (según fuentes encontradas)

- Unos 1,2 m de altura y unos 25 a 29 kg. Es un humanoide chico, del tamaño de un niño de primaria.
- 26 grados de libertad, cámara de profundidad binocular y computadora integrada de 40 a 100 TOPS (Jetson Orin NX).
- Unitree SDK2 y ROS 2 (rosbag2, MoveIt2), compatible con Isaac Sim.
- **Batería de ~1 h** (dato de un revendedor).
- Carga útil baja. Unitree lo orienta a investigación y desarrollo, no a la industria.
- Precio de referencia de unos USD 5.900 a 6.000 para el modelo base.
- **`xr_teleoperate` oficial ya soporta el R1** desde la versión v1.6 (29/07/2026): opciones `--arm R1_A5` y `R1_A7`, cascos Quest 3, PICO 4 Ultra y Apple Vision Pro, y manos Dex3-1, Inspire y BrainCo. El README no dice qué mano corresponde al R1. Antes esto se consideraba un bloqueante.
- **Seguridad informática:** el paper arXiv 2509.14139 reporta una vulnerabilidad en la configuración por Bluetooth (BLE) y claves fijas de fábrica compartidas entre el G1, el H1 y el R1.

## 3. Estado del arte con el R1 específicamente

**No se encontró ninguna aplicación del R1 en uso real.** Solo investigación, casi toda sobre movimiento y control:
- arXiv 2610.30540: reasignación de movimiento humano al robot para caminar y manipular a la vez, probado en el R1 real.
- arXiv 2610.36615 (HumiMimic): dataset de interacción entre persona y humanoide, ejecutado en un R1 Edu.
- arXiv 2609.33484 (AMBIT): seguimiento con los dos brazos usando cadera y cintura en el R1.
- St. Clair College (Canadá) lo compró para inspección, manipulación de materiales y formación. Todavía no hay resultados publicados.

→ **Hay un espacio vacío:** una aplicación útil y bien documentada con el R1 sería de las primeras.

## 4. Tendencias generales con humanoides en 2026

- World Robot Conference (Beijing, agosto 2026): el foco pasó de "correr y saltar" a tareas prácticas. Se mostró inspección de tableros eléctricos con cámara térmica, robots barista, cuidado emocional y servicios.
- Gobiernos: seguridad pública, respuesta ante desastres y atención en oficinas (Davao, Filipinas), y dirección del tránsito (Hangzhou, China).
- Laboratorios: robots humanoides que operan equipos existentes sin modificarlos (Elsie de Tactus AI, LabDroid Maholo en Tokio).

## 5. Ideas evaluadas y opinión del usuario

| # | Idea | Estado |
|---|---|---|
| – | Robot anfitrión o guía, limpieza, agarre asistido | **Descartadas** antes de esta conversación |
| 1 | Primera respuesta ante materiales peligrosos (fugas de gas, válvulas) | No convenció |
| 2 | Maniobras teleoperadas en tableros eléctricos | No convenció |
| 3 | Inspección de calidad en la industria automotriz | No convenció |
| 4 | Intérprete de Lengua de Señas Argentina | No convenció. Riesgo: pocos grados de libertad en los dedos, sin cara expresiva, requiere validación de la comunidad sorda |
| 5 | "Cuerpo prestado": una persona con ELA o tetraplejia actúa a través del robot con autonomía compartida | Propuesta, sin respuesta clara |
| 6 | El robot aprende una tarea en vivo por demostración | Propuesta, sin respuesta clara |
| 7 | El robot ceba un mate (gancho cultural) | Era para la presentación, ya no aplica |
| 8 | Terapia asistida por robot para niños con autismo (TEA) | Propuesta. Hay evidencia: metaanálisis de Kouroupa 2022, g = 0,35 en lo social; el 67 % usó humanoides. Requiere socio clínico y comité de ética |
| 9 | Laboratorio que trabaja de noche con equipos existentes | Continuidad del plan original. Duda sobre la precisión del R1 |
| 10 | Clasificación junto a una cinta transportadora (por ejemplo, retirar residuos peligrosos como baterías de litio) | **Rechazada por el usuario:** no aprovecha el humanoide completo y ya está resuelta con tecnologías más simples, como robots delta con ventosa |
| 11 | **Avatar escolar para chicos hospitalizados**: el chico internado va a la escuela "dentro" del R1, camina, levanta la mano, hace gestos y agarra objetos | **Última propuesta, todavía sin respuesta.** Ventaja: el R1 tiene la altura de un chico de primaria. Hoy existen robots de telepresencia escolar como el AV1, pero son una cabeza con cámara sin cuerpo. Riesgos: seguridad física entre chicos, uso del casco VR en menores, batería de ~1 h, necesidad de hospital y escuela como socios y de comité de ética |
| 12 | Tareas tipo DARPA Robotics Challenge (puertas, válvulas, escaleras, herramientas) con autonomía compartida | Alternativa sin socios externos. Menos original |

## 6. Criterios que surgieron para "aprovechar el humanoide completo"

Una buena aplicación debería cumplir varios de estos criterios:
1. **Entorno hecho para personas** que no se puede adaptar (escaleras, puertas, herramientas, mobiliario).
2. **Caminar y manipular con las dos manos a la vez.**
3. **El cuerpo comunica:** gestos, mirada, señalar, presencia social.
4. **Aprende de personas sin traducir:** la teleoperación con VR y los datos de LeRobot pasan casi directo al robot.
5. **Es el cuerpo de alguien que no puede estar ahí:** telepresencia física, no una pantalla.

Y además:
- Debe ser **útil de verdad**: un problema real con beneficiarios concretos, no un espectáculo.
- **No debe resolverse mejor con una máquina más simple**, como un brazo fijo, una base con ruedas, un robot delta o una tablet.
- Idealmente, que el **tamaño chico del R1 sea una ventaja** y no una limitación.
- Idealmente, que **use IA en el borde** (por la tesis): inferencia en el robot, privacidad, latencia y consumo.
- Que aproveche lo que el equipo ya tiene planificado: teleoperación con VR, LeRobot, gemelo digital en simulación, percepción y voz.

## 7. Pregunta para la otra IA

Con este contexto, ¿qué **otras aplicaciones útiles e impactantes** se te ocurren para un humanoide chico (~1,2 m, unos 25 kg, ~1 h de batería, manos articuladas, teleoperación con VR disponible) que **aprovechen el cuerpo humanoide completo**, que no estén ya resueltas por tecnologías más simples y que tengan sentido en Córdoba, Argentina? Por cada idea, justificá **por qué hace falta un humanoide** según los criterios de la sección 6, y señalá los riesgos y si existe algo parecido.

## 8. Fuentes principales

- xr_teleoperate (soporte del R1 en v1.6): https://github.com/unitreerobotics/xr_teleoperate
- arXiv 2610.30540, 2610.36615, 2609.33484 (trabajos con el R1), arXiv 2509.14139 (vulnerabilidad BLE)
- St. Clair College y el R1: https://humanoid.guide/st-clair-college-adds-unitree-r1-for-humanoid-research/
- Comparación entre R1 y R1 EDU: https://reef-robotics.io/blog/unitree-r1-vs-r1-edu/
- Metaanálisis sobre robots y TEA (Kouroupa 2022): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9216612/
- Autonomía compartida con un manipulador asistivo (Frontiers 2026): https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2025.1718713/pdf
- Humanoides en laboratorios: https://interestingengineering.com/ai-robotics/us-firms-elsie-robot-help-clinical-labs
- World Robot Conference 2026: http://en.people.cn/n3/2026/0831/c90000-20494105.html
