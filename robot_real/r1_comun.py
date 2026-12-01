"""Datos comunes del R1 (índices de motor en el mensaje unitree_hg LowCmd/LowState).

Tomados de los ejemplos oficiales unitree_sdk2_python/example/r1/low_level/r1_A5|A7_low_level_example.py
"""

BRAZOS = {
    "A5": {  # brazos de 5 grados de libertad
        "L_hombro_pitch": 15, "L_hombro_roll": 16, "L_hombro_yaw": 17, "L_codo": 18, "L_muneca_roll": 19,
        "R_hombro_pitch": 22, "R_hombro_roll": 23, "R_hombro_yaw": 24, "R_codo": 25, "R_muneca_roll": 26,
    },
    "A7": {  # brazos de 7 grados de libertad
        "L_hombro_pitch": 15, "L_hombro_roll": 16, "L_hombro_yaw": 17, "L_codo": 18,
        "L_muneca_roll": 19, "L_muneca_pitch": 20, "L_muneca_yaw": 21,
        "R_hombro_pitch": 22, "R_hombro_roll": 23, "R_hombro_yaw": 24, "R_codo": 25,
        "R_muneca_roll": 26, "R_muneca_pitch": 27, "R_muneca_yaw": 28,
    },
}
CABEZA = {"cabeza_pitch": 29, "cabeza_yaw": 30}

# Ganancias de los ejemplos oficiales: 100/2 hombro y codo, 50/2 muñecas, cabeza 50/2 y 10/0.1
def ganancias(nombre):
    if nombre == "cabeza_pitch":
        return 50.0, 2.0
    if nombre == "cabeza_yaw":
        return 10.0, 0.1
    if "muneca" in nombre:
        return 50.0, 2.0
    return 100.0, 2.0


def iniciar_dds(interfaz):
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    ChannelFactoryInitialize(0, interfaz)
