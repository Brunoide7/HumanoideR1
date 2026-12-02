# To-do – visita al CUDAR

Ordenado por prioridad: lo primero es lo que destraba a los demás.

## Antes de salir de casa

- [ ] Copiar la carpeta `Humanoide_R1` entera a un pendrive (rama `sprint/sim-teleop`, incluye `sim/`).
- [ ] Quest 3S cargado y configurado con la cuenta de Meta (las actualizaciones iniciales son largas).
- [ ] Llevar cargador del Quest, cable Ethernet y, si hay, un router WiFi hogareño.

## 1. Identificar el robot (lo necesitan los 3)

- [ ] **Manos:** foto de frente y de dorso, cantidad de dedos, logo o etiqueta, cable o conector.
- [ ] **Brazos:** contar los motores de un brazo de hombro a mano (muñeca con 3 → A7; si no, A5). Foto del brazo entero.
- [ ] **Etiqueta del robot**, caja, factura o app de Unitree: modelo exacto y variante.
- [ ] **PC2 / Jetson:** modelo y su IP (manual, app o la de fábrica, 192.168.123.164).
- [ ] **Elementos físicos:** ¿soporte o grúa para colgarlo? ¿control remoto? ¿parada de emergencia? ¿manual? ¿batería y cargador? ¿cuánto dura la carga?
- [ ] **Puerto Ethernet del robot:** dónde está.

> No prender el robot si estoy solo.

## 2. Dejar instalado el entorno en la PC del CUDAR

- [ ] Verificar Ubuntu 22.04 e internet (la instalación baja los repos de Unitree).
- [ ] `bash sim/setup_env.sh`
- [ ] `bash sim/run_fake_demo.sh reach`: tiene que abrir el simulador con el robot moviendo los brazos.
- [ ] Anotar cada paso y cada problema: es la guía de arranque para los otros líderes.

## 3. Si sobra tiempo: Quest contra la simulación

- [ ] Quest y PC en la misma red (router propio o el AP, si se puede).
- [ ] Seguir el checklist de `sim/README.md`: `run_sim.sh` + `run_teleop.sh`, abrir la URL en el Quest y entrar en VR.
- [ ] Anotar si se ve bien y cuánta demora se siente.

## 4. Datos para el soporte de red

- [ ] **AP / PoE:** foto de la etiqueta (marca y modelo), quién lo administra y si hay clave para configurarlo.

## 5. Logística

- [ ] **Accesos:** horarios del CUDAR, fin de semana, lunes 7/12 (día no laborable) y quién tiene las llaves.
- [ ] Quién puede ser la segunda persona de seguridad cuando se prenda el robot.
- [ ] **Guille:** pedirle el repositorio del proyecto.

## Al volver

- [ ] Mandar al grupo las fotos y los datos: mano, brazo, Jetson, IP, accesos.
- [ ] Completar en el informe lo que figura como "a confirmar".
- [ ] Definir los líderes de cada objetivo.
