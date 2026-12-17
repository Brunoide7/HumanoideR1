# Humanoide R1 – CUDAR (UTN Córdoba)

Contexto del proyecto para retomar la conversación desde cualquier PC.

## Objetivo
Presentación pública del robot humanoide Unitree R1 EDU (manos articuladas) del CUDAR ante el gobernador y el intendente de Córdoba. Tiene que hacer algo útil y con impacto (no solo bailar), mostrando tecnología de punta. No hace falta autonomía total. No es para un organismo/empresa externa. Sin fecha: se presenta cuando esté listo (roadmap por hitos).

Descartado: robot anfitrión/guía (trivial), limpieza del cartel, agarre asistido (B2).

## Dirección elegida
Laboratorio químico y biológico (con agua/sustitutos) + teleoperación con realidad virtual: operador en otra habitación con casco VR viendo las cámaras del robot en tiempo real.
Extras: B1 realidad aumentada con info de reactivos, B3 háptica (pista opcional), B4 sensores en el robot (gases/térmica), B5 de teleoperado a autónomo (datos LeRobot → subtareas), órdenes por voz, simulación/gemelo digital obligatorio antes del robot real.

Paper de referencia: `2610.00718v1.pdf` (teleoperación de un G1 con Quest 3 + pedales, xr_teleoperate, LeRobot).
Bloqueante: xr_teleoperate oficial no soporta el R1 (sí G1/H1/H1_2/H2) → hay que portarlo.

## Roadmap
Claude Doc: https://claude.ai/artifact/M2Hrf3j7pysFizJGhT32p4 (actualizar ese doc, no crear otro).
Fases F0–F6 con hitos H0–H6 y criterios numéricos; háptica como pista paralela (Hx). F0 incluye prueba de factibilidad de 2 semanas (brazo real siguiendo al casco). H2 = teleoperación real, con punto de corte → plan B GELLO. H6 = 20 corridas, ≥18 sin intervención; recién ahí se fija fecha.
Grupos: Coordinación, G1 Simulación, G2 Teleoperación (camino crítico), G3 Percepción/AR/sensores, G4 Autonomía y voz, Escenografía.
Autonomía: primera de "muy deseable", con botón si falla la voz. En el evento la PC con GPU solo teleopera; el gemelo va en visor liviano.

## Cámaras del R1 (hallazgos 17/12/2026)
Explicación visual: https://claude.ai/artifact/JeUt33ZcVor59fKheLx3tz
- Red interna 192.168.123.0/24: solo `.161` (placa de control Unitree, cerrada) y `.164` (Jetson de desarrollo, user `unitree`, interfaz `eth10`). La Jetson además arma un AP WiFi en 10.42.0.1.
- **Muñecas**: 2 cámaras USB Abham (HHWei) en la Jetson, MJPG hasta 2688×1520, `/dev/video0` (puerto 1.2) y `/dev/video2` (puerto 1.1); `video1`/`video3` son metadatos. Comparten serial `HHW001` → identificarlas por `physical_path`/`by-path`, no por serial.
- **Cabeza**: cámara binocular (estéreo) según la ficha oficial de Unitree, conectados a la `.161`, no aparecen en `/dev`. Se obtiene una foto por pedido con el servicio DDS `videohub` (`GetImageSample`, api 1001) usando el `VideoClient` del Go2 del SDK oficial: `example/go2/front_camera/capture_image.py eth10` → JPEG 1280×720 (~359 KB), solo el **ojo derecho** (comprobado tapando), gran angular (ojo de pez, hay que calibrar). El otro ojo no sale por videohub. Medido: 57 pedidos/s con 17 ms por pedido, pero solo ~14–15 fotos distintas/s (el resto repetidas). `~/head_stream.py -` hace de stream MJPEG (descarta repetidas): `ssh unitree@192.168.123.164 "~/miniforge3/envs/o2/bin/python3 ~/head_stream.py -" | ffplay -f mjpeg -fflags nobuffer -flags low_delay -framedrop -` funciona en vivo en la notebook.
- En la Jetson: entorno `~/miniforge3/envs/o2` tiene `cyclonedds` y `unitree_sdk2py` (en `~/o2/third_party/unitree_sdk2_python`). Scripts propios en `~/`: `dds_ls.py` (lista tópicos DDS), `head_cam.py` (lee `rt/frontvideostream`), `head_fps.py` (mide fps de videohub), `head_snap.py <archivo>`, `head_stream.py [-]`.
- Tópico `rt/frontvideostream` (`Go2FrontVideoData_`, H.264 720p/360p/180p) existe pero dio 0 frames: probablemente se activa a pedido (pistas: `rt/videohub/inner`, `rt/webrtcreq`).
- Pendiente: obtener el ojo izquierdo y más de 15 fps (¿la app enciende `frontvideostream`?), consultar a Unitree acceso oficial a los dos ojos.
- Alternativa no oficial (solo exploración): `legion1581/unitree_webrtc_connect` (soporta R1, requiere clave AES por robot desde la cuenta Unitree). No usar para el evento.
- Si la cabeza no alcanza (fps o mono): cámara estéreo USB propia en la cabeza vía teleimager v2.0.8 (ya instalado en `~/teleimager`, config sin completar).

## Archivos
- `Roadmap Humanoide R1 – CUDAR.docx` – roadmap exportado
- `resumen-proyecto.html`, `analisis-roadmap.html`, `sintesis-papers.html` – documentos de apoyo
