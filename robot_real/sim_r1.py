"""Gemelo mínimo del R1 en MuJoCo que habla DDS igual que el robot real
(publica rt/lowstate, escucha rt/lowcmd, formato unitree_hg). El robot queda
"colgado" (pelvis fija en el aire), como en las pruebas reales.

Usa el modelo oficial de github.com/unitreerobotics/unitree_mujoco (unitree_robots/r1).
El modelo tiene 29 motores en el orden del R1 A7 (sin cabeza).

Uso:
  python3 sim_r1.py --scene ~/unitree_mujoco/unitree_robots/r1/scene.xml
  python3 sim_r1.py --scene ... --headless --segundos 20     (sin ventana)
Luego, en otra terminal:  python3 leer_brazos.py lo --arm A7
"""
import argparse
import threading
import time

import mujoco
import numpy as np

from unitree_sdk2py.core.channel import ChannelPublisher, ChannelSubscriber, ChannelFactoryInitialize
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowState_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

p = argparse.ArgumentParser()
p.add_argument("--scene", required=True, help="ruta a unitree_mujoco/unitree_robots/r1/scene.xml")
p.add_argument("--interfaz", default="lo")
p.add_argument("--headless", action="store_true")
p.add_argument("--segundos", type=float, default=0, help="duración (0 = infinito)")
a = p.parse_args()

model = mujoco.MjModel.from_xml_path(a.scene)
data = mujoco.MjData(model)
nu = model.nu
jnt = model.actuator_trnid[:, 0]
qadr = model.jnt_qposadr[jnt]
vadr = model.jnt_dofadr[jnt]

# "Colgar" el robot: fijar la base flotante 15 cm más arriba
mujoco.mj_forward(model, data)
base0 = data.qpos[:7].copy()
base0[2] += 0.15

ChannelFactoryInitialize(0, a.interfaz)
crc = CRC()
lock = threading.Lock()
cmd = {"q": np.zeros(nu), "dq": np.zeros(nu), "tau": np.zeros(nu), "kp": np.zeros(nu), "kd": np.zeros(nu)}
cmd["kd"][:] = 1.0  # sin comando: articulaciones amortiguadas (como damping)


def on_cmd(msg: LowCmd_):
    with lock:
        for i in range(nu):
            m = msg.motor_cmd[i]
            on = m.mode == 1
            cmd["q"][i], cmd["dq"][i], cmd["tau"][i] = m.q, m.dq, m.tau
            cmd["kp"][i] = m.kp if on else 0.0
            cmd["kd"][i] = m.kd if on else 1.0


sub = ChannelSubscriber("rt/lowcmd", LowCmd_)
sub.Init(on_cmd, 10)
pub = ChannelPublisher("rt/lowstate", LowState_)
pub.Init()
st = unitree_hg_msg_dds__LowState_()

viewer = None
if not a.headless:
    import mujoco.viewer
    viewer = mujoco.viewer.launch_passive(model, data)

print(f"Simulación R1 corriendo ({nu} motores). Publicando rt/lowstate en '{a.interfaz}'.")
dt = model.opt.timestep
t_ini = time.perf_counter()
paso = 0
pub_cada = max(1, round(0.002 / dt))
while True:
    q = data.qpos[qadr]
    dq = data.qvel[vadr]
    with lock:
        u = cmd["tau"] + cmd["kp"] * (cmd["q"] - q) + cmd["kd"] * (cmd["dq"] - dq)
    data.ctrl[:] = u
    mujoco.mj_step(model, data)
    data.qpos[:7] = base0
    data.qvel[:6] = 0.0
    paso += 1

    if paso % pub_cada == 0:
        for i in range(nu):
            st.motor_state[i].q = float(data.qpos[qadr[i]])
            st.motor_state[i].dq = float(data.qvel[vadr[i]])
            st.motor_state[i].tau_est = float(data.actuator_force[i])
        st.imu_state.quaternion = [float(x) for x in base0[3:7]]
        st.tick = paso
        st.crc = crc.Crc(st)
        pub.Write(st)

    if viewer is not None:
        if not viewer.is_running():
            break
        if paso % max(1, round(0.02 / dt)) == 0:
            viewer.sync()
    if a.segundos and paso * dt >= a.segundos:
        break
    espera = t_ini + paso * dt - time.perf_counter()
    if espera > 0:
        time.sleep(espera)
