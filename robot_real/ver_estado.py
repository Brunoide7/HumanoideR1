"""Muestra TODO el estado de bajo nivel del robot (rt/lowstate): las 35 ranuras de motor
(posición, velocidad, torque, temperatura, voltaje), la IMU y el modo. Solo lee.

Uso:  python3 ver_estado.py enx7cc2c6437ca0
      python3 ver_estado.py enx7cc2c6437ca0 --todos    (incluye ranuras que parecen vacías)
"""
import argparse
import math
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

from r1_comun import iniciar_dds

# Nombres de ranura según el modelo oficial del R1 (unitree_mujoco) y los ejemplos A5/A7.
NOMBRES = [
    "L_cadera_pitch", "L_cadera_roll", "L_cadera_yaw", "L_rodilla", "L_tobillo_pitch", "L_tobillo_roll",
    "R_cadera_pitch", "R_cadera_roll", "R_cadera_yaw", "R_rodilla", "R_tobillo_pitch", "R_tobillo_roll",
    "cintura_roll", "cintura_yaw", "cintura_pitch",
    "L_hombro_pitch", "L_hombro_roll", "L_hombro_yaw", "L_codo", "L_muneca_roll", "L_muneca_pitch", "L_muneca_yaw",
    "R_hombro_pitch", "R_hombro_roll", "R_hombro_yaw", "R_codo", "R_muneca_roll", "R_muneca_pitch", "R_muneca_yaw",
    "cabeza_pitch", "cabeza_yaw", "(31)", "(32)", "(33)", "(34)",
]

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--hz", type=float, default=1.0)
p.add_argument("--todos", action="store_true")
a = p.parse_args()

ult = {"msg": None, "n": 0}


def cb(msg):
    ult["msg"] = msg
    ult["n"] += 1


iniciar_dds(a.interfaz)
sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(cb, 10)

n_prev, t_prev = 0, time.time()
try:
    while True:
        time.sleep(1.0 / a.hz)
        m = ult["msg"]
        if m is None:
            print("Esperando rt/lowstate ...")
            continue
        ahora = time.time()
        frec = (ult["n"] - n_prev) / (ahora - t_prev)
        n_prev, t_prev = ult["n"], ahora
        imu = m.imu_state
        print("\033[2J\033[H", end="")  # limpiar pantalla
        print(f"rt/lowstate  {frec:5.0f} Hz   mode_machine={m.mode_machine}  mode_pr={m.mode_pr}  tick={m.tick}")
        print(f"IMU rpy[°]  = {math.degrees(imu.rpy[0]):+7.1f} {math.degrees(imu.rpy[1]):+7.1f} {math.degrees(imu.rpy[2]):+7.1f}"
              f"   gyro[rad/s] = {imu.gyroscope[0]:+.2f} {imu.gyroscope[1]:+.2f} {imu.gyroscope[2]:+.2f}")
        print(f"accel[m/s²] = {imu.accelerometer[0]:+6.2f} {imu.accelerometer[1]:+6.2f} {imu.accelerometer[2]:+6.2f}"
              f"   temp IMU = {imu.temperature} °C")
        print(f"\n{'#':>2} {'articulación':<16}{'q[°]':>8}{'dq[r/s]':>9}{'tau[Nm]':>9}{'temp[°C]':>10}{'volt':>7}{'mode':>5}{'estado':>8}")
        for i, ms in enumerate(m.motor_state):
            vacia = ms.q == 0 and ms.dq == 0 and ms.tau_est == 0 and ms.temperature[0] == 0
            if vacia and not a.todos:
                continue
            print(f"{i:>2} {NOMBRES[i]:<16}{math.degrees(ms.q):+8.1f}{ms.dq:+9.2f}{ms.tau_est:+9.2f}"
                  f"{ms.temperature[0]:>6}/{ms.temperature[1]:<3}{ms.vol:7.1f}{ms.mode:>5}{ms.motorstate:>8}")
        print("\nCtrl+C para salir. Ranuras vacías ocultas (usar --todos para verlas).")
except KeyboardInterrupt:
    pass
