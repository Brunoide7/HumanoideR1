"""Devuelve los brazos a Unitree cuando nuestro programa murió sin soltarlos.

Prueba B2 (4/12): si alcanzar_poses.py muere de golpe (kill -9, corte de luz de la notebook no: corre en
la Jetson; pero sí un error), Unitree NO tiene timeout: sigue aplicando el último comando de rt/arm_sdk
con peso 100, y los brazos quedan congelados en esa pose. Este script toma la pose ACTUAL (no mueve) y
baja el peso de 100 a 0 en unos segundos: los brazos vuelven despacio a la pose de Unitree.

Uso (en la Jetson):  bash ~/o2/o2_brazos/jetson/correr.sh robot_real/soltar_brazos.py eth10
"""
import argparse
import time

from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

BRAZOS = list(range(15, 20)) + list(range(22, 27))   # A5: hombro pitch/roll/yaw, codo, muñeca roll
KP = {15: 40, 16: 40, 17: 40, 18: 40, 19: 30, 22: 40, 23: 40, 24: 40, 25: 40, 26: 30}

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--rampa", type=float, default=4.0, help="segundos para bajar el peso 100 → 0 (default 4)")
p.add_argument("--dominio", type=int, default=0)
a = p.parse_args()
ChannelFactoryInitialize(a.dominio, a.interfaz)

estado = {}
sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(lambda m: estado.update(msg=m), 10)
t0 = time.time()
while "msg" not in estado and time.time() - t0 < 3:
    time.sleep(0.05)
if "msg" not in estado:
    raise SystemExit("No llega rt/lowstate: revisar la interfaz.")
m0 = estado["msg"]

pub = ChannelPublisher("rt/arm_sdk", LowCmd_); pub.Init()
crc = CRC()
cmd = unitree_hg_msg_dds__LowCmd_()
cmd.mode_machine = m0.mode_machine
for i in BRAZOS:
    cmd.motor_cmd[i].mode = 1
    cmd.motor_cmd[i].q = m0.motor_state[i].q      # la pose actual: al empezar no se mueve nada
    cmd.motor_cmd[i].kp = KP[i]
    cmd.motor_cmd[i].kd = 2.0

dt = 1 / 250
pasos = max(1, int(a.rampa / dt))
print(f"Soltando los brazos: peso 100 → 0 en {a.rampa:.0f} s, desde la pose actual ...")
for k in range(pasos + 1):
    cmd.mode_pr = int(round(100 * (1 - k / pasos)))
    cmd.crc = crc.Crc(cmd)
    pub.Write(cmd)
    time.sleep(dt)
for _ in range(50):                               # unos mensajes más con peso 0, por las dudas
    cmd.mode_pr = 0; cmd.crc = crc.Crc(cmd); pub.Write(cmd); time.sleep(dt)
print("Listo: brazos en manos de Unitree.")
