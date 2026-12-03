# O2 – Brazos y torso del R1

Script que lleva las dos manos del R1 (brazos A5) a 3 poses sobre la mesa, usando la IK y el
controlador oficiales de `xr_teleoperate`. Registra lo pedido contra lo alcanzado, sin pasar
límites. El mismo script corre en la simulación (`--sim`) y en el robot real (`--iface <interfaz>`).

**Guía completa, con dibujos y el procedimiento del robot real:** abrí `o2_brazos/guia_o2.html`
en el navegador.

```bash
xdg-open o2_brazos/guia_o2.html
```

## Inicio rápido (simulación)

Desde la carpeta del repo. La instalación se hace una sola vez por PC (5 a 15 minutos):

```bash
bash sim/setup_env.sh
```

Terminal 1, el robot virtual:

```bash
bash sim/run_sim.sh --arm A5 --pose-inicial colgado --no-camera
```

Terminal 2, las 3 poses (teclas: `p` pausa, `c` continúa, `x` parada):

```bash
~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --sim
```

Los resultados quedan en `o2_brazos/resultados/<fecha>_sim/`.

## Robot real

Solo con el robot **colgado** y una segunda persona con el control remoto. Seguí el procedimiento
de la guía (sección “Robot real”). El cambio respecto de la simulación es la opción:

```bash
~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --iface <interfaz-ethernet>
```

## Motion mode (brazos sobre la locomoción de Unitree)

Con `--motion` el script publica en `rt/arm_sdk` en vez de `rt/lowcmd`. El control de Unitree sigue
activo: piernas, equilibrio, joystick y app. Toma y devuelve los brazos con una rampa de peso
(`mode_pr`, 0 a 100). Se prueba igual en la simulación:

```bash
~/micromamba/envs/tv/bin/python o2_brazos/alcanzar_poses.py --sim --motion
```

En el robot real va por escalones (colgado, parado, caminando): ver la guía, sección “Motion mode”,
y `O2_brazos.md`.

## Archivos

| Archivo | Para qué |
|---|---|
| `alcanzar_poses.py` | El script de las 3 poses (sim y real) |
| `poses_o2.yaml` | Las poses, en metros desde la cintura (x adelante, y izquierda, z arriba) |
| `O2_brazos.md` | Documentación viva: estado, articulaciones, seguridad, resultados, bitácora |
| `guia_o2.html` | Guía paso a paso |
| `resultados/` | Corridas; incluye las de referencia en simulación |
