# Herramientas para el robot real

Se corren desde la notebook conectada al robot por cable, con el entorno `tv`
(el que crea `bash sim/setup_env.sh`). Reemplazá `enx7cc2c6437ca0` por tu interfaz Ethernet
(`ip -br link`). La configuración de red está en `o2_brazos/guia_o2.html`, sección “Robot real”.

| Script | Qué hace | Mueve motores |
|---|---|---|
| `ver_estado.py` | Muestra posición, temperatura y errores de todos los motores | No |
| `modo_seguro.py` | Pone el robot en torque cero o en damping | Los afloja: robot **colgado** |
| `r1_comun.py` | Números de motor del R1 y arranque de DDS (lo usan los otros) | — |

```bash
~/micromamba/envs/tv/bin/python robot_real/ver_estado.py enx7cc2c6437ca0
```

```bash
~/micromamba/envs/tv/bin/python robot_real/modo_seguro.py enx7cc2c6437ca0 damp
```

Si el modo seguro no responde (por ejemplo después de usar debug mode), agregá `--bajo-nivel`.
