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

## Estado actual (dic 2026)
La presentación ya se hizo y salió bien. Ahora la línea es **IA propia en el robot, por gusto y de a poco**: ver `ia/README.md`, etapas 0–6, empezando por la percepción y la voz, que no mueven el robot.
Hardware: Jetson Orin de 100 TOPS en el robot y una PC con RTX 5070 Ti (PyTorch cu128) para entrenar.

## Archivos
- `Roadmap Humanoide R1 – CUDAR.docx` – roadmap exportado
- `ia/` – IA propia: etapas y scripts (`ia/etapa0/` = diagnóstico de cámara, micrófono y parlante)
- `resumen-proyecto.html`, `analisis-roadmap.html`, `sintesis-papers.html` – documentos de apoyo
