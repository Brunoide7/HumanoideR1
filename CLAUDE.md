# Humanoide R1 – CUDAR (UTN Córdoba)

Contexto del proyecto para retomar la conversación desde cualquier PC.

## Objetivo
Presentación pública del robot humanoide Unitree R1 EDU (manos articuladas) del CUDAR ante el gobernador y el intendente de Córdoba. Tiene que hacer algo útil y con impacto (no solo bailar), mostrando tecnología de punta. No hace falta autonomía total. No es para un organismo/empresa externa. Sin fecha: se presenta cuando esté listo (roadmap por hitos).

Descartado: robot anfitrión/guía (trivial), limpieza del cartel, agarre asistido (B2).

## Dirección elegida
Laboratorio químico y biológico (con agua/sustitutos) + teleoperación con realidad virtual: operador en otra habitación con casco VR viendo las cámaras del robot en tiempo real.
Extras: B1 realidad aumentada con info de reactivos, B3 háptica (pista opcional), B4 sensores en el robot (gases/térmica), B5 de teleoperado a autónomo (datos LeRobot → subtareas), órdenes por voz, simulación/gemelo digital obligatorio antes del robot real.

Paper de referencia: `2610.00718v1.pdf` (teleoperación de un G1 con Quest 3 + pedales, xr_teleoperate, LeRobot).
xr_teleoperate oficial YA soporta el R1 (`--arm R1_A5` / `R1_A7`); el SDK Python trae ejemplos `example/r1`. Ya no hay que portarlo.

## Roadmap
Claude Doc: https://claude.ai/artifact/M2Hrf3j7pysFizJGhT32p4 (actualizar ese doc, no crear otro).
Fases F0–F6 con hitos H0–H6 y criterios numéricos; háptica como pista paralela (Hx). F0 incluye prueba de factibilidad de 2 semanas (brazo real siguiendo al casco). H2 = teleoperación real, con punto de corte → plan B GELLO. H6 = 20 corridas, ≥18 sin intervención; recién ahí se fija fecha.
Grupos: Coordinación, G1 Simulación, G2 Teleoperación (camino crítico), G3 Percepción/AR/sensores, G4 Autonomía y voz, Escenografía.
Autonomía: primera de "muy deseable", con botón si falla la voz. En el evento la PC con GPU solo teleopera; el gemelo va en visor liviano.

## Estado (dic 2026)
- Conexión al robot real lograda desde notebook Ubuntu 24.04 (adaptador `enx7cc2c6437ca0`, IP 192.168.123.222; Jetson 192.168.123.164).
- Scripts en `robot_real/` (ver `robot_real/README.md` y `robot_real/CONEXION_JETSON.md`).
- Respaldo de la Jetson tomado con `respaldo_jetson.sh` (queda en la notebook, `~/r1_respaldo/`; no subir `archivos/` al repo: puede tener claves).

## Archivos
- `Roadmap Humanoide R1 – CUDAR.docx` – roadmap exportado
- `resumen-proyecto.html`, `analisis-roadmap.html`, `sintesis-papers.html` – documentos de apoyo
