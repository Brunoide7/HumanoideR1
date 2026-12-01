"""Paso 4: SOLO LEE el estado de los brazos. No envía ningún comando (riesgo cero).

Uso:
  Robot real:  python3 leer_brazos.py enp3s0 --arm A5
  Simulación:  python3 leer_brazos.py lo --arm A7
"""
import argparse
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

from r1_comun import BRAZOS, CABEZA, iniciar_dds

p = argparse.ArgumentParser()
p.add_argument("interfaz", help="interfaz de red conectada al robot (ver `ip a`), o 'lo' para simulación")
p.add_argument("--arm", choices=["A5", "A7"], default="A7")
p.add_argument("--hz", type=float, default=2.0, help="frecuencia de impresión")
a = p.parse_args()

joints = {**BRAZOS[a.arm], **CABEZA}
ultimo = {"t": 0.0, "n": 0}


def cb(msg: LowState_):
    ultimo["n"] += 1
    ahora = time.time()
    if ahora - ultimo["t"] < 1.0 / a.hz:
        return
    ultimo["t"] = ahora
    print(f"--- mode_machine={msg.mode_machine}  msgs recibidos={ultimo['n']}  "
          f"rpy=({msg.imu_state.rpy[0]:+.2f},{msg.imu_state.rpy[1]:+.2f},{msg.imu_state.rpy[2]:+.2f})")
    print("  " + "  ".join(f"{k}={msg.motor_state[i].q:+.2f}" for k, i in joints.items()))


iniciar_dds(a.interfaz)
sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(cb, 10)
print("Escuchando rt/lowstate ... (Ctrl+C para salir). Si no aparece nada en 5 s, revisá interfaz/IP/firewall.")
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass
