"""Graba rt/lowstate a un CSV (para analizar después, sin robot). Solo lee.

Uso:  python3 grabar_estado.py enx7cc2c6437ca0 --segundos 10 --salida estado.csv
Columnas: t, mode_machine, imu (rpy, gyro, accel) y por cada motor 0..34: q, dq, tau, temp.
"""
import argparse
import csv
import sys
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

from r1_comun import iniciar_dds

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--segundos", type=float, default=10.0)
p.add_argument("--hz", type=float, default=100.0, help="frecuencia de muestreo del CSV")
p.add_argument("--salida", default="estado.csv")
a = p.parse_args()

ult = {"msg": None}
iniciar_dds(a.interfaz)
sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(lambda m: ult.__setitem__("msg", m), 10)

t0 = time.time()
while ult["msg"] is None:
    if time.time() - t0 > 5:
        sys.exit("No llega rt/lowstate en 5 s.")
    time.sleep(0.05)

cab = ["t", "mode_machine", "roll", "pitch", "yaw", "gx", "gy", "gz", "ax", "ay", "az"]
for i in range(35):
    cab += [f"q{i}", f"dq{i}", f"tau{i}", f"temp{i}"]

n = 0
with open(a.salida, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cab)
    t_ini = time.time()
    while (t := time.time() - t_ini) < a.segundos:
        m = ult["msg"]
        imu = m.imu_state
        fila = [f"{t:.3f}", m.mode_machine, *imu.rpy, *imu.gyroscope, *imu.accelerometer]
        for ms in m.motor_state:
            fila += [f"{ms.q:.5f}", f"{ms.dq:.4f}", f"{ms.tau_est:.3f}", ms.temperature[0]]
        w.writerow(fila)
        n += 1
        time.sleep(max(0.0, t_ini + n / a.hz - time.time()))
print(f"Guardadas {n} muestras en {a.salida}")
