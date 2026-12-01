"""Activa el BRAZO IZQUIERDO en control de posición y lo mueve con el teclado, articulación
por articulación. El resto del robot queda en damping (amortiguado, sin fuerza).

!!! En el robot real apaga el control de equilibrio de Unitree: robot COLGADO o acostado,
!!! y alguien con el control remoto.

Uso:
  python3 brazo_izquierdo.py enx7cc2c6437ca0 --arm A5
  python3 brazo_izquierdo.py lo --arm A7 --sim                (simulación)

Teclas:
  1..5 (1..7 en A7)  elegir articulación         w / s   subir / bajar el objetivo
  [ / ]              paso más chico / más grande  r       volver a la pose inicial
  espacio            activar / aflojar el brazo   x       salir (afloja suave y termina)

Seguridad: el objetivo se mueve a ≤30°/s, la rigidez sube/baja en 1,5 s, y los objetivos
se limitan a los rangos articulares del modelo oficial del R1 (con margen).
"""
import argparse
import math
import os
import select
import sys
import termios
import threading
import time
import tty

from unitree_sdk2py.core.channel import ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

from r1_comun import BRAZOS, ganancias, iniciar_dds

# Rangos [rad] del modelo oficial (unitree_mujoco/unitree_robots/r1/R1_C++.xml).
# Muñeca pitch/yaw (A7) no tienen rango en el modelo: se usa uno conservador. VERIFICAR en el robot.
RANGOS = {
    "L_hombro_pitch": (-3.1416, 2.0944),
    "L_hombro_roll": (-0.2269, 2.4784),
    "L_hombro_yaw": (-1.9199, 1.9199),
    "L_codo": (-0.9756, 2.1852),
    "L_muneca_roll": (-1.9199, 1.9199),
    "L_muneca_pitch": (-0.8, 0.8),
    "L_muneca_yaw": (-0.8, 0.8),
}
MARGEN = math.radians(5)
VEL_MAX = math.radians(30)   # rad/s del objetivo
T_RAMPA = 1.5                # s para activar/aflojar
KD_RESTO = 2.0               # damping del resto del robot
DT = 0.002

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--arm", choices=["A5", "A7"], required=True)
p.add_argument("--sim", action="store_true")
p.add_argument("--rigidez", type=float, default=0.6, help="fracción de las ganancias oficiales (0.1–1.0)")
a = p.parse_args()
a.rigidez = min(max(a.rigidez, 0.1), 1.0)

izq = {k: i for k, i in BRAZOS[a.arm].items() if k.startswith("L_")}
nombres = list(izq)

if not a.sim:
    print("ATENCIÓN: se DESACTIVA el control de equilibrio. Robot colgado y alguien con el control remoto.")
    if input("Escribí SI para continuar: ").strip() != "SI":
        sys.exit("Cancelado.")

iniciar_dds(a.interfaz)
if not a.sim:
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    msc = MotionSwitcherClient()
    msc.SetTimeout(5.0)
    msc.Init()
    while True:
        status, result = msc.CheckMode()
        if status != 0:
            sys.exit(f"No se pudo consultar el modo (status={status}).")
        if not result["name"]:
            break
        print(f"Liberando modo '{result['name']}' ...")
        msc.ReleaseMode()
        time.sleep(1)

estado = {"msg": None}
sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(lambda m: estado.__setitem__("msg", m), 10)
pub = ChannelPublisher("rt/lowcmd", LowCmd_)
pub.Init()
t0 = time.time()
while estado["msg"] is None:
    if time.time() - t0 > 5:
        sys.exit("No llega rt/lowstate en 5 s.")
    time.sleep(0.05)


def q_actual(k):
    return estado["msg"].motor_state[izq[k]].q


def limitar(k, v):
    lo, hi = RANGOS[k]
    return min(max(v, lo + MARGEN), hi - MARGEN)


q_ini = {k: q_actual(k) for k in nombres}
s = {
    "objetivo": dict(q_ini),     # lo que pide el usuario
    "cmd": dict(q_ini),          # lo que se manda (sigue al objetivo a VEL_MAX)
    "activo": True,              # rigidez deseada: activo -> 1, flojo -> 0
    "factor": 0.0,               # rigidez actual 0..1 (rampa)
    "sel": 0,
    "paso": math.radians(2),
    "fin": False,
}
cmd = unitree_hg_msg_dds__LowCmd_()
crc = CRC()


def bucle_control():
    t_ini, n = time.perf_counter(), 0
    while True:
        m = estado["msg"]
        meta = 1.0 if s["activo"] and not s["fin"] else 0.0
        paso_f = DT / T_RAMPA
        s["factor"] = min(meta, s["factor"] + paso_f) if s["factor"] < meta else max(meta, s["factor"] - paso_f)
        if s["factor"] == 0.0:
            # brazo flojo: el comando sigue a la posición real para reactivar sin saltos
            for k in nombres:
                s["cmd"][k] = q_actual(k)
                s["objetivo"][k] = limitar(k, q_actual(k)) if not s["fin"] else s["objetivo"][k]
            if s["fin"]:
                return
        else:
            for k in nombres:
                d = s["objetivo"][k] - s["cmd"][k]
                s["cmd"][k] += max(-VEL_MAX * DT, min(VEL_MAX * DT, d))

        cmd.mode_pr = 0
        cmd.mode_machine = m.mode_machine
        for i, mc in enumerate(cmd.motor_cmd):
            mc.mode, mc.q, mc.dq, mc.tau, mc.kp, mc.kd = 1, 0.0, 0.0, 0.0, 0.0, KD_RESTO
        for k in nombres:
            kp, kd = ganancias(k)
            mc = cmd.motor_cmd[izq[k]]
            mc.q = s["cmd"][k]
            mc.kp = kp * a.rigidez * s["factor"]
            mc.kd = max(kd * a.rigidez, KD_RESTO * (1 - s["factor"]))
        cmd.crc = crc.Crc(cmd)
        pub.Write(cmd)
        n += 1
        espera = t_ini + n * DT - time.perf_counter()
        if espera > 0:
            time.sleep(espera)


hilo = threading.Thread(target=bucle_control, daemon=True)
hilo.start()

print(__doc__.split("Teclas:")[1].split("Seguridad")[0])
fd = sys.stdin.fileno()
viejo = termios.tcgetattr(fd)
try:
    tty.setcbreak(fd)
    while hilo.is_alive():
        if select.select([sys.stdin], [], [], 0.1)[0]:
            c = os.read(fd, 1).decode(errors="ignore")
            k = nombres[s["sel"]]
            if c.isdigit() and 1 <= int(c) <= len(nombres):
                s["sel"] = int(c) - 1
            elif c in "w+":
                s["objetivo"][k] = limitar(k, s["objetivo"][k] + s["paso"])
            elif c in "s-":
                s["objetivo"][k] = limitar(k, s["objetivo"][k] - s["paso"])
            elif c == "]":
                s["paso"] = min(s["paso"] * 2, math.radians(16))
            elif c == "[":
                s["paso"] = max(s["paso"] / 2, math.radians(0.5))
            elif c == "r":
                s["objetivo"] = {kk: limitar(kk, v) for kk, v in q_ini.items()}
            elif c == " ":
                s["activo"] = not s["activo"]
            elif c == "x":
                break
        k = nombres[s["sel"]]
        est = "ACTIVO" if s["activo"] else "flojo "
        sys.stdout.write(
            f"\r[{est} rig {s['factor']*100:3.0f}%] {s['sel']+1}:{k:<15} paso {math.degrees(s['paso']):4.1f}°  "
            f"q={math.degrees(q_actual(k)):+6.1f}°  obj={math.degrees(s['objetivo'][k]):+6.1f}°   ")
        sys.stdout.flush()
except KeyboardInterrupt:
    pass
finally:
    s["fin"] = True
    print("\nAflojando el brazo ...")
    hilo.join(timeout=T_RAMPA + 1)
    termios.tcsetattr(fd, termios.TCSADRAIN, viejo)
    print("Terminado. Robot sin comandos: damping con el control remoto o reiniciar para volver al modo normal.")
